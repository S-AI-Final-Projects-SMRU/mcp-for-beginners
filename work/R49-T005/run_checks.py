"""Executable verification harness for R49-T005."""

from __future__ import annotations

import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from typing import Any, Dict, List, Tuple

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
LAB_DIR = (
    REPO_ROOT
    / "11-MCPServerHandsOnLabs"
    / "05-MCP-Server"
    / "applied-labs"
    / "r49-t005"
)
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"

INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2, 5, 3),
    ("multiply", -3, -4, 12),
)


def run_fresh_python(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def run_scenario_probe(
    name: str,
    input_desc: str,
    expected: Dict[str, Any],
    probe_body: str,
) -> Dict[str, Any]:
    script = f"""
import json, sys
sys.path.insert(0, {str(LAB_DIR)!r})
import example

{probe_body}
"""
    proc = run_fresh_python(script)
    if proc.returncode != 0:
        raise RuntimeError(f"Scenario '{name}' exited {proc.returncode}: {proc.stderr}")

    actual = json.loads(proc.stdout)
    if actual != expected:
        raise AssertionError(f"Scenario '{name}' mismatch:\nexpected={expected}\nactual={actual}")

    return {
        "scenario": name,
        "fresh_process": True,
        "exit_code": proc.returncode,
        "passed": True,
        "input": input_desc,
        "expected_output": expected,
        "actual_output": actual,
    }


def main() -> int:
    version_proc = subprocess.run(
        [sys.executable, "--version"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    python_version = (version_proc.stdout or version_proc.stderr).strip()

    unittest_cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005",
        "-p",
        "test_*.py",
        "-v",
    ]
    unittest_proc = subprocess.run(
        unittest_cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    unittest_output = (unittest_proc.stdout + "\n" + unittest_proc.stderr).strip()
    match = re.search(r"Ran (\d+) tests?", unittest_output)
    test_count = int(match.group(1)) if match else 0
    if unittest_proc.returncode != 0 or test_count <= 0:
        raise RuntimeError(
            f"unittest discovery failed (exit={unittest_proc.returncode}, count={test_count}):\n{unittest_output}"
        )

    cli_proc = subprocess.run(
        [sys.executable, "11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005/example.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    if (
        cli_output["valid_calls"]["add"]["result"] != 5
        or cli_output["valid_calls"]["multiply"]["result"] != 6
        or cli_output["adapter_calls"] != [["add", 2, 3], ["multiply", 2, 3]]
    ):
        raise AssertionError(f"example.py CLI output mismatch: {cli_output}")

    comparison_rows: List[Dict[str, Any]] = []
    for tool, a, b, expected_val in INDEPENDENT_EXPECTED_TABLE:
        probe = run_fresh_python(
            f"""
import json, sys
sys.path.insert(0, {str(LAB_DIR)!r})
import example
resp = example.dispatch_tool_call({{"tool": {tool!r}, "arguments": {{"a": {a!r}, "b": {b!r}}}}})
print(json.dumps({{"ok": resp["ok"], "result": resp["result"]}}))
"""
        )
        if probe.returncode != 0:
            raise RuntimeError(f"Comparison probe failed for {tool}({a}, {b}): {probe.stderr}")
        parsed = json.loads(probe.stdout)
        if not parsed["ok"] or parsed["result"] != expected_val:
            raise AssertionError(
                f"Independent comparison mismatch for {tool}({a}, {b}): expected={expected_val}, actual={parsed['result']}"
            )
        comparison_rows.append(
            {
                "tool": tool,
                "a": a,
                "b": b,
                "expected": expected_val,
                "actual": parsed["result"],
                "matched": True,
            }
        )

    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="normal_local_adapter",
            input_desc="add(2, 3) and multiply(2, 3) via DeterministicLocalAdapter",
            expected={"add": 5, "multiply": 6, "calls": [["add", 2, 3], ["multiply", 2, 3]]},
            probe_body="""
adapter = example.DeterministicLocalAdapter()
r1 = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2, "b": 3}}, dependency=adapter)
r2 = example.dispatch_tool_call({"tool": "multiply", "arguments": {"a": 2, "b": 3}}, dependency=adapter)
print(json.dumps({"add": r1["result"], "multiply": r2["result"], "calls": [list(c) for c in adapter.calls]}))
""",
        ),
        run_scenario_probe(
            name="substitute_callable_injection",
            input_desc="Inject custom callable into dispatch_tool_call",
            expected={"ok": True, "result": 100, "received": [["add", 2, 3]]},
            probe_body="""
received = []
def custom(tool, a, b):
    received.append([tool, a, b])
    return 100
r = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2, "b": 3}}, dependency=custom)
print(json.dumps({"ok": r["ok"], "result": r["result"], "received": received}))
""",
        ),
        run_scenario_probe(
            name="dependency_exception_handled",
            input_desc="Inject failing dependency raising TimeoutError",
            expected={"ok": False, "is_error": True, "result": None, "error_code": "DEPENDENCY_ERROR"},
            probe_body="""
def failing(tool, a, b):
    raise TimeoutError("simulated timeout")
r = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2, "b": 3}}, dependency=failing)
print(json.dumps({"ok": r["ok"], "is_error": r["is_error"], "result": r["result"], "error_code": r["error"]["code"]}))
""",
        ),
        run_scenario_probe(
            name="invalid_calls_never_invoke_dependency",
            input_desc="Unknown tool and string argument with DeterministicLocalAdapter",
            expected={"unknown_code": "UNKNOWN_TOOL", "string_code": "VALIDATION_ERROR", "adapter_calls": []},
            probe_body="""
adapter = example.DeterministicLocalAdapter()
r1 = example.dispatch_tool_call({"tool": "subtract", "arguments": {"a": 2, "b": 3}}, dependency=adapter)
r2 = example.dispatch_tool_call({"tool": "add", "arguments": {"a": "2", "b": 3}}, dependency=adapter)
print(json.dumps({"unknown_code": r1["error"]["code"], "string_code": r2["error"]["code"], "adapter_calls": adapter.calls}))
""",
        ),
    ]

    if not DELIBERATE_FAILURE_SCRIPT.is_file():
        raise FileNotFoundError(f"Deliberate failure script not found: {DELIBERATE_FAILURE_SCRIPT}")

    failure_proc = subprocess.run(
        [sys.executable, str(DELIBERATE_FAILURE_SCRIPT.relative_to(REPO_ROOT)), "-v"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    failure_output = (failure_proc.stdout + "\n" + failure_proc.stderr).strip()
    if failure_proc.returncode == 0 or "AssertionError" not in failure_output or "5 != 999" not in failure_output:
        raise RuntimeError(f"Deliberate failure check did not fail as expected:\n{failure_output}")

    assertion_match = re.search(r"^AssertionError:.*$", failure_output, re.MULTILINE)
    if assertion_match is None:
        raise RuntimeError(f"Could not extract AssertionError line:\n{failure_output}")
    actual_failure_summary = assertion_match.group(0).strip()

    evidence: Dict[str, Any] = {
        "task_id": "R49-T005",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005/example.py",
            "exit_code": cli_proc.returncode,
            "actual_output": cli_output,
        },
        "independent_comparison": comparison_rows,
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T005/deliberate_failure_check.py -v",
            "actual_exit_code": failure_proc.returncode,
            "expected_vs_actual": actual_failure_summary,
            "output": failure_output,
        },
    }

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T005 Verification Evidence",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005 -p \"test_*.py\"`",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "## Independent Expected-Result Comparison",
        "",
        "| Tool | a | b | Expected | Actual | Matched |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in comparison_rows:
        md_lines.append(
            f"| `{row['tool']}` | `{row['a']}` | `{row['b']}` | `{row['expected']}` | `{row['actual']}` | `{row['matched']}` |"
        )

    md_lines.extend(
        [
            "",
            "## Fresh-Process Scenario & Dependency Probes",
            "",
            "| Scenario | Input | Expected | Actual | Exit Code |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for s in scenarios:
        md_lines.append(
            f"| `{s['scenario']}` | `{s['input']}` | `{json.dumps(s['expected_output'])}` | `{json.dumps(s['actual_output'])}` | `{s['exit_code']}` |"
        )
    md_lines.append(
        f"| `deliberate_failure_check` | `add(2, 3) == 999` | Nonzero exit, `5 != 999` | Exit `{failure_proc.returncode}`, `{actual_failure_summary}` | `{failure_proc.returncode}` |"
    )

    (WORK_DIR / "evidence.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "unittest_exit_code": unittest_proc.returncode,
                "unittest_count": test_count,
                "comparison_count": len(comparison_rows),
                "scenario_count": len(scenarios),
                "deliberate_failure_exit_code": failure_proc.returncode,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
