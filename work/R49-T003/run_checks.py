"""Executable verification harness for R49-T003.

Runs unittest discovery, the fixture CLI, independent fresh-process scenario
probes, independent expected-result table comparison, and the deliberate
wrong-result failure check, then records evidence in ``work/R49-T003/``.
"""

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
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "01-first-server" / "applied-labs" / "r49-t003"
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"

INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2.5, 4.0, 1.5),
    ("multiply", -3, -4, 12),
)

EXPECTED_CLI_OUTPUT: Dict[str, Any] = {
    "valid_calls": {
        "add": {
            "ok": True,
            "is_error": False,
            "tool": "add",
            "arguments": {"a": 2, "b": 3},
            "result": 5,
            "error": None,
        },
        "multiply": {
            "ok": True,
            "is_error": False,
            "tool": "multiply",
            "arguments": {"a": 2, "b": 3},
            "result": 6,
            "error": None,
        },
    },
    "boundary_calls": {
        "smallest_int": {
            "ok": True,
            "is_error": False,
            "tool": "add",
            "arguments": {"a": 0, "b": 0},
            "result": 0,
            "error": None,
        },
        "negative_and_decimal": {
            "ok": True,
            "is_error": False,
            "tool": "add",
            "arguments": {"a": -2.5, "b": 4.0},
            "result": 1.5,
            "error": None,
        },
    },
    "error_cases": {
        "unknown_tool": {
            "ok": False,
            "is_error": True,
            "tool": "subtract",
            "arguments": {"a": 2, "b": 3},
            "result": None,
            "error": {
                "code": "UNKNOWN_TOOL",
                "message": "Unknown tool 'subtract'. Allowed tools: add, multiply.",
            },
        },
        "string_argument": {
            "ok": False,
            "is_error": True,
            "tool": "add",
            "arguments": {"a": "2", "b": 3},
            "result": None,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Argument 'a' must be a finite int or float, got str.",
            },
        },
        "boolean_argument": {
            "ok": False,
            "is_error": True,
            "tool": "add",
            "arguments": {"a": True, "b": 3},
            "result": None,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Argument 'a' must be a finite int or float, got bool (True).",
            },
        },
        "missing_argument": {
            "ok": False,
            "is_error": True,
            "tool": "add",
            "arguments": {"a": 2},
            "result": None,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Missing required argument(s): b.",
            },
        },
        "extra_argument": {
            "ok": False,
            "is_error": True,
            "tool": "multiply",
            "arguments": {"a": 2, "b": 3, "c": 4},
            "result": None,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Unexpected extra argument(s): c.",
            },
        },
    },
}


def run_fresh_python(code: str) -> subprocess.CompletedProcess[str]:
    """Run a Python snippet in a fresh subprocess from the repository root."""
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
    """Execute a dispatch probe in a fresh subprocess and assert expected output."""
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
        raise AssertionError(
            f"Scenario '{name}' mismatch:\nexpected={expected}\nactual={actual}"
        )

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

    # 1. Run official unittest discovery command.
    unittest_cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "03-GettingStarted/01-first-server/applied-labs/r49-t003",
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

    # 2. Run fixture CLI and validate full JSON equality.
    cli_cmd = [
        sys.executable,
        "03-GettingStarted/01-first-server/applied-labs/r49-t003/example.py",
    ]
    cli_proc = subprocess.run(
        cli_cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    if cli_output != EXPECTED_CLI_OUTPUT:
        raise AssertionError(
            f"example.py CLI output mismatch:\nexpected={EXPECTED_CLI_OUTPUT}\nactual={cli_output}"
        )

    # 3. Independent expected-result table comparison in a fresh process.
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
                f"Independent comparison mismatch for {tool}({a}, {b}): "
                f"expected={expected_val}, actual={parsed['result']}"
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

    # 4. Independent fresh-process scenario probes.
    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="normal_add",
            input_desc='{"tool": "add", "arguments": {"a": 2, "b": 3}}',
            expected={"ok": True, "is_error": False, "result": 5, "error": None},
            probe_body="""
r = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2, "b": 3}})
print(json.dumps({"ok": r["ok"], "is_error": r["is_error"], "result": r["result"], "error": r["error"]}))
""",
        ),
        run_scenario_probe(
            name="normal_multiply",
            input_desc='{"tool": "multiply", "arguments": {"a": 2, "b": 3}}',
            expected={"ok": True, "is_error": False, "result": 6, "error": None},
            probe_body="""
r = example.dispatch_tool_call({"tool": "multiply", "arguments": {"a": 2, "b": 3}})
print(json.dumps({"ok": r["ok"], "is_error": r["is_error"], "result": r["result"], "error": r["error"]}))
""",
        ),
        run_scenario_probe(
            name="boundary_smallest_int",
            input_desc='{"tool": "add", "arguments": {"a": 0, "b": 0}}',
            expected={"ok": True, "result": 0, "result_type": "int"},
            probe_body="""
r = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 0, "b": 0}})
print(json.dumps({"ok": r["ok"], "result": r["result"], "result_type": type(r["result"]).__name__}))
""",
        ),
        run_scenario_probe(
            name="boundary_negative_and_decimal",
            input_desc="add(-2.5, 4.0) and multiply(-3, -4)",
            expected={"add_result": 1.5, "multiply_result": 12},
            probe_body="""
r1 = example.dispatch_tool_call({"tool": "add", "arguments": {"a": -2.5, "b": 4.0}})
r2 = example.dispatch_tool_call({"tool": "multiply", "arguments": {"a": -3, "b": -4}})
print(json.dumps({"add_result": r1["result"], "multiply_result": r2["result"]}))
""",
        ),
    ]

    invalid_cases = [
        ("invalid_unknown_tool", '{"tool": "subtract", "arguments": {"a": 2, "b": 3}}', '{"tool": "subtract", "arguments": {"a": 2, "b": 3}}', "UNKNOWN_TOOL"),
        ("invalid_string_argument", '{"tool": "add", "arguments": {"a": "2", "b": 3}}', '{"tool": "add", "arguments": {"a": "2", "b": 3}}', "VALIDATION_ERROR"),
        ("invalid_boolean_argument", '{"tool": "add", "arguments": {"a": True, "b": 3}}', '{"tool": "add", "arguments": {"a": True, "b": 3}}', "VALIDATION_ERROR"),
        ("invalid_missing_argument", '{"tool": "add", "arguments": {"a": 2}}', '{"tool": "add", "arguments": {"a": 2}}', "VALIDATION_ERROR"),
        ("invalid_extra_argument", '{"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}', '{"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}', "VALIDATION_ERROR"),
        ("invalid_nan_argument", '{"tool": "add", "arguments": {"a": float("nan"), "b": 1}}', '{"tool": "add", "arguments": {"a": float("nan"), "b": 1}}', "VALIDATION_ERROR"),
    ]

    for name, desc, req_expr, expected_code in invalid_cases:
        scenarios.append(
            run_scenario_probe(
                name=name,
                input_desc=desc,
                expected={
                    "ok": False,
                    "is_error": True,
                    "result": None,
                    "error_code": expected_code,
                    "executed_tools": [],
                },
                probe_body=f"""
executed = []
spy_registry = {{
    "add": lambda a, b: (executed.append("add"), example._tool_add(a, b))[1],
    "multiply": lambda a, b: (executed.append("multiply"), example._tool_multiply(a, b))[1],
}}
r = example.dispatch_tool_call({req_expr}, registry=spy_registry)
print(json.dumps({{
    "ok": r["ok"],
    "is_error": r["is_error"],
    "result": r["result"],
    "error_code": r["error"]["code"],
    "executed_tools": executed,
}}))
""",
            )
        )

    # 5. Deliberate wrong-result failure check.
    if not DELIBERATE_FAILURE_SCRIPT.is_file():
        raise FileNotFoundError(
            f"Deliberate failure script not found: {DELIBERATE_FAILURE_SCRIPT}"
        )

    failure_cmd = [
        sys.executable,
        str(DELIBERATE_FAILURE_SCRIPT.relative_to(REPO_ROOT)),
        "-v",
    ]
    failure_proc = subprocess.run(
        failure_cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    failure_output = (failure_proc.stdout + "\n" + failure_proc.stderr).strip()
    if failure_proc.returncode == 0:
        raise RuntimeError("Deliberate failure check unexpectedly exited with 0!")
    if "AssertionError" not in failure_output or "5 != 999" not in failure_output:
        raise RuntimeError(
            "Deliberate failure check exited nonzero without expected AssertionError '5 != 999':\n"
            f"{failure_output}"
        )

    assertion_match = re.search(r"^AssertionError:.*$", failure_output, re.MULTILINE)
    if assertion_match is None or "5 != 999" not in assertion_match.group(0):
        raise RuntimeError(
            f"Could not extract AssertionError line from output:\n{failure_output}"
        )
    actual_failure_summary = assertion_match.group(0).strip()

    evidence: Dict[str, Any] = {
        "task_id": "R49-T003",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "commands": [
            'python3 -m unittest discover -s 03-GettingStarted/01-first-server/applied-labs/r49-t003 -p "test_*.py"',
            "python3 03-GettingStarted/01-first-server/applied-labs/r49-t003/example.py",
            "python3 work/R49-T003/run_checks.py",
            "python3 work/R49-T003/deliberate_failure_check.py -v",
        ],
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 03-GettingStarted/01-first-server/applied-labs/r49-t003 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 03-GettingStarted/01-first-server/applied-labs/r49-t003/example.py",
            "exit_code": cli_proc.returncode,
            "passed": cli_output == EXPECTED_CLI_OUTPUT,
            "expected_output": EXPECTED_CLI_OUTPUT,
            "actual_output": cli_output,
        },
        "independent_comparison": comparison_rows,
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T003/deliberate_failure_check.py -v",
            "expected_exit_code": "nonzero (!= 0)",
            "actual_exit_code": failure_proc.returncode,
            "input": "dispatch add(2, 3) and deliberately assert result == 999",
            "expected_vs_actual": actual_failure_summary,
            "passed_expectation_of_failure": True,
            "output": failure_output,
        },
    }

    evidence_json_path = WORK_DIR / "evidence.json"
    evidence_json_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T003 Verification Evidence",
        "",
        "## Tool and Runtime Versions",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Commands Executed",
        "",
        "- `python3 -m unittest discover -s 03-GettingStarted/01-first-server/applied-labs/r49-t003 -p \"test_*.py\"`",
        "- `python3 03-GettingStarted/01-first-server/applied-labs/r49-t003/example.py`",
        "- `python3 work/R49-T003/run_checks.py`",
        "- `python3 work/R49-T003/deliberate_failure_check.py -v`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "```text",
        unittest_output,
        "```",
        "",
        "## Independent Expected-Result Comparison",
        "",
        "| Tool | Input a | Input b | Expected | Actual | Matched |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]

    for row in comparison_rows:
        md_lines.append(
            f"| `{row['tool']}` | `{row['a']}` | `{row['b']}` | `{row['expected']}` | `{row['actual']}` | `{row['matched']}` |"
        )

    md_lines.extend(
        [
            "",
            "## Fresh-Process Scenario Matrix",
            "",
            "| Scenario | Input | Expected Output | Actual Output | Exit Code |",
            "| --- | --- | --- | --- | --- |",
        ]
    )

    for s in scenarios:
        md_lines.append(
            f"| `{s['scenario']}` | `{s['input']}` | `{json.dumps(s['expected_output'])}` | `{json.dumps(s['actual_output'])}` | `{s['exit_code']}` |"
        )

    md_lines.extend(
        [
            f"| `deliberate_failure_check` | `{evidence['deliberate_failure_check']['input']}` | Nonzero exit (`!= 0`), `AssertionError` with `5 != 999` | Exit `{failure_proc.returncode}`, `{actual_failure_summary}` | `{failure_proc.returncode}` |",
            "",
            "## Deliberate Failure Check Output",
            "",
            "- Command: `python3 work/R49-T003/deliberate_failure_check.py -v`",
            f"- Exit code: `{failure_proc.returncode}` (verified nonzero)",
            "",
            "```text",
            failure_output,
            "```",
            "",
        ]
    )

    evidence_md_path = WORK_DIR / "evidence.md"
    evidence_md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "unittest_exit_code": unittest_proc.returncode,
                "unittest_count": test_count,
                "comparison_count": len(comparison_rows),
                "scenario_count": len(scenarios),
                "deliberate_failure_exit_code": failure_proc.returncode,
                "evidence_json": str(evidence_json_path.relative_to(REPO_ROOT)),
                "evidence_md": str(evidence_md_path.relative_to(REPO_ROOT)),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
