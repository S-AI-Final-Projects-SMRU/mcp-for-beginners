"""Executable verification harness for R49-T008."""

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
LAB_DIR = REPO_ROOT / "11-MCPServerHandsOnLabs" / "03-Setup" / "applied-labs" / "r49-t008"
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
        "11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008",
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
        [sys.executable, "11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008/example.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    if (
        cli_output["failed_request"]["ok"] is not False
        or cli_output["failed_request"]["error"]["code"] != "VALIDATION_ERROR"
        or cli_output["recovered_request"]["ok"] is not True
        or cli_output["recovered_request"]["result"] != 5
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
            raise AssertionError(f"Comparison mismatch for {tool}({a}, {b}): {parsed}")
        comparison_rows.append(
            {"tool": tool, "a": a, "b": b, "expected": expected_val, "actual": parsed["result"], "matched": True}
        )

    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="failure_isolation_and_recovery",
            input_desc="INVALID_MISSING_B_REQUEST then RECOVERY_VALID_REQUEST with spy registry",
            expected={
                "failed_ok": False,
                "failed_code": "VALIDATION_ERROR",
                "executed_after_failure": [],
                "recovered_ok": True,
                "recovered_result": 5,
                "executed_after_recovery": ["add"],
            },
            probe_body="""
executed = []
spy = {"add": lambda a, b: (executed.append("add"), a + b)[1], "multiply": lambda a, b: (executed.append("multiply"), a * b)[1]}
r_fail = example.dispatch_tool_call(example.INVALID_MISSING_B_REQUEST, registry=spy)
after_fail = list(executed)
r_ok = example.dispatch_tool_call(example.RECOVERY_VALID_REQUEST, registry=spy)
print(json.dumps({
    "failed_ok": r_fail["ok"],
    "failed_code": r_fail["error"]["code"],
    "executed_after_failure": after_fail,
    "recovered_ok": r_ok["ok"],
    "recovered_result": r_ok["result"],
    "executed_after_recovery": executed,
}))
""",
        ),
        run_scenario_probe(
            name="missing_a_and_unknown_tool",
            input_desc="add(b=3) and subtract(2, 3)",
            expected={"missing_a_code": "VALIDATION_ERROR", "unknown_code": "UNKNOWN_TOOL"},
            probe_body="""
r1 = example.dispatch_tool_call({"tool": "add", "arguments": {"b": 3}})
r2 = example.dispatch_tool_call({"tool": "subtract", "arguments": {"a": 2, "b": 3}})
print(json.dumps({"missing_a_code": r1["error"]["code"], "unknown_code": r2["error"]["code"]}))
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
        "task_id": "R49-T008",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008/example.py",
            "exit_code": cli_proc.returncode,
            "actual_output": cli_output,
        },
        "independent_comparison": comparison_rows,
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T008/deliberate_failure_check.py -v",
            "actual_exit_code": failure_proc.returncode,
            "expected_vs_actual": actual_failure_summary,
            "output": failure_output,
        },
    }

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T008 Verification Evidence",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008 -p \"test_*.py\"`",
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
            "## Fresh-Process Scenario Probes",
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
