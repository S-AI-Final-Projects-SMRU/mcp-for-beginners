"""Executable verification harness for R49-T010."""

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
LAB_DIR = REPO_ROOT / "01-CoreConcepts" / "applied-labs" / "r49-t010"
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"

EXPECTED_CLI_OUTPUT: Dict[str, Any] = {
    "client_capabilities": ["resources", "tools"],
    "server_capabilities": ["prompts", "tools"],
    "negotiated_capabilities": ["tools"],
    "tools_invocation": {
        "ok": True,
        "capability": "tools",
        "result": "tool executed",
    },
    "resources_invocation": {
        "ok": False,
        "capability": "resources",
        "error": {
            "code": "CAPABILITY_NOT_NEGOTIATED",
            "message": "Capability 'resources' was not negotiated.",
        },
    },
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

    unittest_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "01-CoreConcepts/applied-labs/r49-t010",
            "-p",
            "test_*.py",
            "-v",
        ],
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
        [sys.executable, "01-CoreConcepts/applied-labs/r49-t010/example.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if cli_proc.returncode != 0:
        raise RuntimeError(f"example.py exited {cli_proc.returncode}: {cli_proc.stderr}")
    cli_output = json.loads(cli_proc.stdout)
    if cli_output != EXPECTED_CLI_OUTPUT:
        raise AssertionError(f"example.py CLI output mismatch:\nexpected={EXPECTED_CLI_OUTPUT}\nactual={cli_output}")

    scenarios: List[Dict[str, Any]] = [
        run_scenario_probe(
            name="q1_predict_negotiated_set",
            input_desc="{'tools', 'resources'} & {'tools', 'prompts'}",
            expected={"negotiated": ["tools"]},
            probe_body="""
neg = example.negotiate_capabilities(example.CLIENT_CAPABILITIES, example.SERVER_CAPABILITIES)
print(json.dumps({"negotiated": sorted(neg)}))
""",
        ),
        run_scenario_probe(
            name="q2_diagnose_resources_rejection",
            input_desc="invoke_capability('resources', {'tools'}, spy)",
            expected={"ok": False, "error_code": "CAPABILITY_NOT_NEGOTIATED", "dispatcher_calls": []},
            probe_body="""
calls = []
r = example.invoke_capability("resources", {"tools"}, lambda c: (calls.append(c), c)[1])
print(json.dumps({"ok": r["ok"], "error_code": r["error"]["code"], "dispatcher_calls": calls}))
""",
        ),
        run_scenario_probe(
            name="q3_boundary_policy_and_isolation",
            input_desc="invoke('resources') then invoke('tools') with spy",
            expected={"unsupported_calls": 0, "supported_calls": 1, "tools_ok": True, "tools_result": "tool executed"},
            probe_body="""
calls = []
def spy(c):
    calls.append(c)
    return "tool executed"
example.invoke_capability("resources", {"tools"}, spy)
after_unsupported = len(calls)
r_ok = example.invoke_capability("tools", {"tools"}, spy)
print(json.dumps({"unsupported_calls": after_unsupported, "supported_calls": len(calls), "tools_ok": r_ok["ok"], "tools_result": r_ok["result"]}))
""",
        ),
        run_scenario_probe(
            name="empty_capability_set_boundary",
            input_desc="negotiate_capabilities(set(), {'tools'})",
            expected={"negotiated": []},
            probe_body="""
print(json.dumps({"negotiated": sorted(example.negotiate_capabilities(set(), {"tools"}))}))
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
    if failure_proc.returncode == 0 or "AssertionError" not in failure_output:
        raise RuntimeError(f"Deliberate failure check did not fail as expected:\n{failure_output}")

    assertion_match = re.search(r"^AssertionError:.*$", failure_output, re.MULTILINE)
    if assertion_match is None:
        raise RuntimeError(f"Could not extract AssertionError line:\n{failure_output}")
    actual_failure_summary = assertion_match.group(0).strip()

    evidence: Dict[str, Any] = {
        "task_id": "R49-T010",
        "environment": {
            "python_version": python_version,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": 'python3 -m unittest discover -s 01-CoreConcepts/applied-labs/r49-t010 -p "test_*.py"',
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 01-CoreConcepts/applied-labs/r49-t010/example.py",
            "exit_code": cli_proc.returncode,
            "actual_output": cli_output,
        },
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T010/deliberate_failure_check.py -v",
            "actual_exit_code": failure_proc.returncode,
            "expected_vs_actual": actual_failure_summary,
            "output": failure_output,
        },
    }

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T010 Verification Evidence",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        f"- Command: `python3 -m unittest discover -s 01-CoreConcepts/applied-labs/r49-t010 -p \"test_*.py\"`",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "## Fresh-Process Scenario & Applied-Question Checks",
        "",
        "| Scenario | Input | Expected | Actual | Exit Code |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in scenarios:
        md_lines.append(
            f"| `{s['scenario']}` | `{s['input']}` | `{json.dumps(s['expected_output'])}` | `{json.dumps(s['actual_output'])}` | `{s['exit_code']}` |"
        )
    md_lines.append(
        f"| `deliberate_failure_check` | `{{'tools'}} == {{'tools', 'resources'}}` | Nonzero exit, `AssertionError` | Exit `{failure_proc.returncode}`, `{actual_failure_summary}` | `{failure_proc.returncode}` |"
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
