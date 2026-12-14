"""Executable verification harness for R49-T006."""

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
    / "r49-t006"
)
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"

INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2.5, 4.0, 1.5),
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
        "11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006",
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
        [sys.executable, "11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006/example.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    for key in ("add", "multiply", "unknown_tool", "string_argument"):
        if cli_output[key]["baseline"] != cli_output[key]["refactored"]:
            raise AssertionError(f"CLI baseline/refactored mismatch for {key}")

    comparison_rows: List[Dict[str, Any]] = []
    for tool, a, b, expected_val in INDEPENDENT_EXPECTED_TABLE:
        probe = run_fresh_python(
            f"""
import json, sys
sys.path.insert(0, {str(LAB_DIR)!r})
import example
req = {{"tool": {tool!r}, "arguments": {{"a": {a!r}, "b": {b!r}}}}}
base = example.baseline_dispatch(req)
ref = example.refactored_dispatch(req)
print(json.dumps({{"base": base["result"], "ref": ref["result"], "equal": base == ref}}))
"""
        )
        if probe.returncode != 0:
            raise RuntimeError(f"Comparison probe failed for {tool}({a}, {b}): {probe.stderr}")
        parsed = json.loads(probe.stdout)
        if not parsed["equal"] or parsed["base"] != expected_val or parsed["ref"] != expected_val:
            raise AssertionError(f"Comparison mismatch for {tool}({a}, {b}): {parsed}")
        comparison_rows.append(
            {
                "tool": tool,
                "a": a,
                "b": b,
                "expected": expected_val,
                "baseline_actual": parsed["base"],
                "refactored_actual": parsed["ref"],
                "equivalent": parsed["equal"],
            }
        )

    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="normal_equivalence",
            input_desc="add(2, 3) and multiply(2, 3) in baseline and refactored",
            expected={"add": 5, "multiply": 6, "equivalent": True},
            probe_body="""
r1_b = example.baseline_dispatch({"tool": "add", "arguments": {"a": 2, "b": 3}})
r1_r = example.refactored_dispatch({"tool": "add", "arguments": {"a": 2, "b": 3}})
r2_b = example.baseline_dispatch({"tool": "multiply", "arguments": {"a": 2, "b": 3}})
r2_r = example.refactored_dispatch({"tool": "multiply", "arguments": {"a": 2, "b": 3}})
print(json.dumps({"add": r1_r["result"], "multiply": r2_r["result"], "equivalent": r1_b == r1_r and r2_b == r2_r}))
""",
        ),
        run_scenario_probe(
            name="extracted_validator_used",
            input_desc="Verify refactored_dispatch invokes validate_tool_request",
            expected={"validator_calls": 1, "result": 5},
            probe_body="""
from unittest import mock
with mock.patch.object(example, "validate_tool_request", wraps=example.validate_tool_request) as spy:
    r = example.refactored_dispatch({"tool": "add", "arguments": {"a": 2, "b": 3}})
    print(json.dumps({"validator_calls": spy.call_count, "result": r["result"]}))
""",
        ),
        run_scenario_probe(
            name="failure_isolation_equivalence",
            input_desc="Unknown tool, string, bool, missing, extra args with spy registry",
            expected={"baseline_executed": [], "refactored_executed": [], "all_equivalent": True},
            probe_body="""
reqs = [
    {"tool": "subtract", "arguments": {"a": 2, "b": 3}},
    {"tool": "add", "arguments": {"a": "2", "b": 3}},
    {"tool": "add", "arguments": {"a": True, "b": 3}},
    {"tool": "add", "arguments": {"a": 2}},
    {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}},
]
b_exec, r_exec = [], []
b_spy = {"add": lambda a, b: (b_exec.append("add"), a + b)[1], "multiply": lambda a, b: (b_exec.append("multiply"), a * b)[1]}
r_spy = {"add": lambda a, b: (r_exec.append("add"), a + b)[1], "multiply": lambda a, b: (r_exec.append("multiply"), a * b)[1]}
eq = all(example.baseline_dispatch(q, registry=b_spy) == example.refactored_dispatch(q, registry=r_spy) for q in reqs)
print(json.dumps({"baseline_executed": b_exec, "refactored_executed": r_exec, "all_equivalent": eq}))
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
        "task_id": "R49-T006",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006/example.py",
            "exit_code": cli_proc.returncode,
            "actual_output": cli_output,
        },
        "independent_comparison": comparison_rows,
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T006/deliberate_failure_check.py -v",
            "actual_exit_code": failure_proc.returncode,
            "expected_vs_actual": actual_failure_summary,
            "output": failure_output,
        },
    }

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T006 Verification Evidence",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006 -p \"test_*.py\"`",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "## Independent & Before/After Equivalence Comparison",
        "",
        "| Tool | a | b | Expected | Baseline | Refactored | Equivalent |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in comparison_rows:
        md_lines.append(
            f"| `{row['tool']}` | `{row['a']}` | `{row['b']}` | `{row['expected']}` | `{row['baseline_actual']}` | `{row['refactored_actual']}` | `{row['equivalent']}` |"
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
