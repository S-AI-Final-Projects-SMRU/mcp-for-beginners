"""Executable verification harness for R49-T007."""

from __future__ import annotations

import json
from pathlib import Path
import platform
import re
import subprocess
import sys
from typing import Any, Dict, List

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "04-vscode" / "applied-labs" / "r49-t007"
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"

EXPECTED_WORKED_OUTPUT: Dict[str, Any] = {
    "ok": True,
    "command": "python",
    "args": ["-m", "server", "--port", "8000"],
    "environment_keys": ["API_KEY", "MODE"],
    "environment_values_redacted": True,
}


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
        "03-GettingStarted/04-vscode/applied-labs/r49-t007",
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
        [sys.executable, "03-GettingStarted/04-vscode/applied-labs/r49-t007/example.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    if cli_output != EXPECTED_WORKED_OUTPUT:
        raise AssertionError(f"example.py CLI output mismatch:\nexpected={EXPECTED_WORKED_OUTPUT}\nactual={cli_output}")
    if "secret-example-value" in cli_proc.stdout or "development" in cli_proc.stdout:
        raise AssertionError("Environment secret value leaked into CLI output!")

    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="worked_example_redacted",
            input_desc="WORKED_EXAMPLE_INPUT (command='python', args=['-m','server','--port','8000'], env keys API_KEY/MODE)",
            expected={**EXPECTED_WORKED_OUTPUT, "secret_leaked": False},
            probe_body="""
out = example.validate_launch_config(example.WORKED_EXAMPLE_INPUT)
raw = json.dumps(out)
print(json.dumps({**out, "secret_leaked": ("secret-example-value" in raw or "development" in raw)}))
""",
        ),
        run_scenario_probe(
            name="missing_command_rejected",
            input_desc="{'args': ['-m', 'server'], 'env': {}}",
            expected={"ok": False, "error_code": "INVALID_COMMAND"},
            probe_body="""
out = example.validate_launch_config({"args": ["-m", "server"], "env": {}})
print(json.dumps({"ok": out["ok"], "error_code": out["error"]["code"]}))
""",
        ),
        run_scenario_probe(
            name="string_args_rejected",
            input_desc="{'command': 'python', 'args': '-m server --port 8000', 'env': {}}",
            expected={"ok": False, "error_code": "INVALID_ARGS"},
            probe_body="""
out = example.validate_launch_config({"command": "python", "args": "-m server --port 8000", "env": {}})
print(json.dumps({"ok": out["ok"], "error_code": out["error"]["code"]}))
""",
        ),
        run_scenario_probe(
            name="argument_boundaries_preserved",
            input_desc="{'command': 'python', 'args': ['--label', 'hello world'], 'env': {}}",
            expected={"ok": True, "args": ["--label", "hello world"]},
            probe_body="""
out = example.validate_launch_config({"command": "python", "args": ["--label", "hello world"], "env": {}})
print(json.dumps({"ok": out["ok"], "args": out["args"]}))
""",
        ),
        run_scenario_probe(
            name="no_process_launched",
            input_desc="Spy subprocess.run, subprocess.Popen, os.system",
            expected={"run_calls": 0, "popen_calls": 0, "system_calls": 0},
            probe_body="""
import os, subprocess
from unittest import mock
with mock.patch.object(subprocess, "run") as s_run, mock.patch.object(subprocess, "Popen") as s_popen, mock.patch.object(os, "system") as s_sys:
    example.validate_launch_config(example.WORKED_EXAMPLE_INPUT)
    print(json.dumps({"run_calls": s_run.call_count, "popen_calls": s_popen.call_count, "system_calls": s_sys.call_count}))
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
    if failure_proc.returncode == 0 or "AssertionError" not in failure_output or "'python' != 'node'" not in failure_output:
        raise RuntimeError(f"Deliberate failure check did not fail as expected:\n{failure_output}")

    assertion_match = re.search(r"^AssertionError:.*$", failure_output, re.MULTILINE)
    if assertion_match is None:
        raise RuntimeError(f"Could not extract AssertionError line:\n{failure_output}")
    actual_failure_summary = assertion_match.group(0).strip()

    evidence: Dict[str, Any] = {
        "task_id": "R49-T007",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 03-GettingStarted/04-vscode/applied-labs/r49-t007 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 03-GettingStarted/04-vscode/applied-labs/r49-t007/example.py",
            "exit_code": cli_proc.returncode,
            "passed": cli_output == EXPECTED_WORKED_OUTPUT,
            "expected_output": EXPECTED_WORKED_OUTPUT,
            "actual_output": cli_output,
        },
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T007/deliberate_failure_check.py -v",
            "actual_exit_code": failure_proc.returncode,
            "expected_vs_actual": actual_failure_summary,
            "output": failure_output,
        },
    }

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T007 Verification Evidence",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Command: `python3 -m unittest discover -s 03-GettingStarted/04-vscode/applied-labs/r49-t007 -p \"test_*.py\"`",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "## Fresh-Process Scenario Matrix",
        "",
        "| Scenario | Input | Expected | Actual | Exit Code |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in scenarios:
        md_lines.append(
            f"| `{s['scenario']}` | `{s['input']}` | `{json.dumps(s['expected_output'])}` | `{json.dumps(s['actual_output'])}` | `{s['exit_code']}` |"
        )
    md_lines.append(
        f"| `deliberate_failure_check` | `command == 'node'` | Nonzero exit, `'python' != 'node'` | Exit `{failure_proc.returncode}`, `{actual_failure_summary}` | `{failure_proc.returncode}` |"
    )

    (WORK_DIR / "evidence.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "unittest_exit_code": unittest_proc.returncode,
                "unittest_count": test_count,
                "scenario_count": len(scenarios),
                "deliberate_failure_exit_code": failure_proc.returncode,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
