"""Executable verification harness for R49-T001.

Runs every scenario in a fresh Python subprocess, validates exit codes,
test counts, expected vs actual outputs, and writes evidence artifacts in
``work/R49-T001/``.
"""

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
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "14-sampling" / "applied-labs" / "r49-t001"
DELIBERATE_FAILURE_SCRIPT = WORK_DIR / "deliberate_failure_check.py"


EXPECTED_EXAMPLE_CLI_OUTPUT: Dict[str, Any] = {
    "approve_flow": {
        "initial_consent_status": "pending",
        "initial_request_status": "pending",
        "request_id": "req-blog-summary-001",
        "server_name": "blog-server",
        "model_hint": "gpt-5.1",
        "consent_status": "approved",
        "request_status": "completed",
        "stub_call_count": 1,
        "history": [
            {"consent_status": "pending", "request_status": "pending"},
            {"consent_status": "approved", "request_status": "completed"},
        ],
        "response": {
            "role": "assistant",
            "text": (
                "Deterministic stub abstract: Python was named after Monty Python's "
                "Flying Circus rather than the snake."
            ),
            "model": "local-stub-model",
            "stop_reason": "endTurn",
        },
        "denial_reason": None,
    },
    "deny_flow": {
        "initial_consent_status": "pending",
        "initial_request_status": "pending",
        "request_id": "req-blog-summary-001",
        "server_name": "blog-server",
        "model_hint": "gpt-5.1",
        "consent_status": "denied",
        "request_status": "pending",
        "stub_call_count": 0,
        "history": [
            {"consent_status": "pending", "request_status": "pending"},
            {"consent_status": "denied", "request_status": "pending"},
        ],
        "response": None,
        "denial_reason": "User declined sampling request in client prompt.",
    },
}


def run_fresh_python(code: str) -> subprocess.CompletedProcess[str]:
    """Execute a snippet in a fresh Python process from the repository root."""
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def run_scenario_probe(name: str, input_desc: str, expected: Dict[str, Any], probe_body: str) -> Dict[str, Any]:
    """Run one state-machine scenario in a fresh process and verify output."""
    script = f"""
import json, sys
sys.path.insert(0, {str(LAB_DIR)!r})
import example

{probe_body}
"""
    proc = run_fresh_python(script)
    if proc.returncode != 0:
        raise RuntimeError(f"Scenario {name} exited {proc.returncode}: {proc.stderr}")

    actual = json.loads(proc.stdout)
    passed = actual == expected
    if not passed:
        raise AssertionError(f"Scenario {name} mismatch:\nexpected={expected}\nactual={actual}")

    return {
        "scenario": name,
        "fresh_process": True,
        "exit_code": proc.returncode,
        "passed": passed,
        "input": input_desc,
        "expected_output": expected,
        "actual_output": actual,
    }


def main() -> int:
    python_version_proc = subprocess.run(
        [sys.executable, "--version"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    python_version = (python_version_proc.stdout or python_version_proc.stderr).strip()

    # 1. Run official unittest discovery command from repo root.
    unittest_cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "03-GettingStarted/14-sampling/applied-labs/r49-t001",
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

    # 2. Run example.py CLI in a fresh process.
    example_cmd = [
        sys.executable,
        "03-GettingStarted/14-sampling/applied-labs/r49-t001/example.py",
    ]
    example_proc = subprocess.run(
        example_cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if example_proc.returncode != 0:
        raise RuntimeError(f"example.py failed: {example_proc.stderr}")
    example_output = json.loads(example_proc.stdout)
    if example_output != EXPECTED_EXAMPLE_CLI_OUTPUT:
        raise AssertionError(
            f"example.py CLI output mismatch:\nexpected={EXPECTED_EXAMPLE_CLI_OUTPUT}\nactual={example_output}"
        )

    # 3. Run individual scenario probes in fresh processes.
    scenarios: List[Dict[str, Any]] = []

    scenarios.append(
        run_scenario_probe(
            name="normal_approval",
            input_desc="DEFAULT_FIXTURE_REQUEST -> approve()",
            expected={
                "initial_consent_status": "pending",
                "initial_request_status": "pending",
                "consent_status": "approved",
                "request_status": "completed",
                "stub_call_count": 1,
                "response_model": "local-stub-model",
                "response_stop_reason": "endTurn",
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
initial_consent = m.consent_status
initial_request = m.request_status
resp = m.approve()
print(json.dumps({
    "initial_consent_status": initial_consent,
    "initial_request_status": initial_request,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
    "response_model": resp.model,
    "response_stop_reason": resp.stop_reason,
}))
""",
        )
    )

    scenarios.append(
        run_scenario_probe(
            name="normal_denial",
            input_desc="DEFAULT_FIXTURE_REQUEST -> deny()",
            expected={
                "initial_consent_status": "pending",
                "initial_request_status": "pending",
                "consent_status": "denied",
                "request_status": "pending",
                "stub_call_count": 0,
                "response": None,
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
initial_consent = m.consent_status
initial_request = m.request_status
m.deny(reason="User declined")
print(json.dumps({
    "initial_consent_status": initial_consent,
    "initial_request_status": initial_request,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
    "response": m.response,
}))
""",
        )
    )

    scenarios.append(
        run_scenario_probe(
            name="boundary_repeated_approval",
            input_desc="DEFAULT_FIXTURE_REQUEST -> approve() -> approve()",
            expected={
                "rejected_with": "InvalidConsentTransitionError",
                "consent_status": "approved",
                "request_status": "completed",
                "stub_call_count": 1,
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
m.approve()
rejected_with = None
try:
    m.approve()
except example.InvalidConsentTransitionError as exc:
    rejected_with = type(exc).__name__
print(json.dumps({
    "rejected_with": rejected_with,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
}))
""",
        )
    )

    scenarios.append(
        run_scenario_probe(
            name="boundary_repeated_denial",
            input_desc="DEFAULT_FIXTURE_REQUEST -> deny() -> deny()",
            expected={
                "rejected_with": "InvalidConsentTransitionError",
                "consent_status": "denied",
                "request_status": "pending",
                "stub_call_count": 0,
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
m.deny()
rejected_with = None
try:
    m.deny()
except example.InvalidConsentTransitionError as exc:
    rejected_with = type(exc).__name__
print(json.dumps({
    "rejected_with": rejected_with,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
}))
""",
        )
    )

    scenarios.append(
        run_scenario_probe(
            name="boundary_conflicting_deny_after_approve",
            input_desc="DEFAULT_FIXTURE_REQUEST -> approve() -> deny()",
            expected={
                "rejected_with": "InvalidConsentTransitionError",
                "consent_status": "approved",
                "request_status": "completed",
                "stub_call_count": 1,
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
m.approve()
rejected_with = None
try:
    m.deny()
except example.InvalidConsentTransitionError as exc:
    rejected_with = type(exc).__name__
print(json.dumps({
    "rejected_with": rejected_with,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
}))
""",
        )
    )

    scenarios.append(
        run_scenario_probe(
            name="boundary_conflicting_approve_after_deny",
            input_desc="DEFAULT_FIXTURE_REQUEST -> deny() -> approve()",
            expected={
                "rejected_with": "InvalidConsentTransitionError",
                "consent_status": "denied",
                "request_status": "pending",
                "stub_call_count": 0,
                "response": None,
            },
            probe_body="""
stub = example.DeterministicModelStub()
m = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
m.deny()
rejected_with = None
try:
    m.approve()
except example.InvalidConsentTransitionError as exc:
    rejected_with = type(exc).__name__
print(json.dumps({
    "rejected_with": rejected_with,
    "consent_status": m.consent_status,
    "request_status": m.request_status,
    "stub_call_count": stub.call_count,
    "response": m.response,
}))
""",
        )
    )

    # 4. Deliberate wrong-result failure scenario in a fresh process.
    if not DELIBERATE_FAILURE_SCRIPT.is_file():
        raise FileNotFoundError(
            f"Deliberate failure script is missing: {DELIBERATE_FAILURE_SCRIPT}"
        )

    failure_cmd = [sys.executable, str(DELIBERATE_FAILURE_SCRIPT.relative_to(REPO_ROOT)), "-v"]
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
    if "AssertionError" not in failure_output or "1 != 2" not in failure_output:
        raise RuntimeError(
            "Deliberate failure check exited nonzero without expected AssertionError '1 != 2':\n"
            f"{failure_output}"
        )

    assertion_match = re.search(r"^AssertionError:.*$", failure_output, re.MULTILINE)
    if assertion_match is None or "1 != 2" not in assertion_match.group(0):
        raise RuntimeError(
            f"Could not extract expected AssertionError line from output:\n{failure_output}"
        )
    actual_failure_summary = assertion_match.group(0).strip()

    evidence: Dict[str, Any] = {
        "task_id": "R49-T001",
        "environment": {
            "python_version": python_version,
            "python_executable": sys.executable,
            "platform": platform.platform(),
            "test_tool": f"Python stdlib unittest ({python_version})",
        },
        "unittest_discovery": {
            "command": "python3 -m unittest discover -s 03-GettingStarted/14-sampling/applied-labs/r49-t001 -p \"test_*.py\"",
            "exit_code": unittest_proc.returncode,
            "test_count": test_count,
            "output": unittest_output,
        },
        "example_cli": {
            "command": "python3 03-GettingStarted/14-sampling/applied-labs/r49-t001/example.py",
            "exit_code": example_proc.returncode,
            "passed": example_output == EXPECTED_EXAMPLE_CLI_OUTPUT,
            "expected_output": EXPECTED_EXAMPLE_CLI_OUTPUT,
            "actual_output": example_output,
        },
        "scenario_probes": scenarios,
        "deliberate_failure_check": {
            "command": "python3 work/R49-T001/deliberate_failure_check.py -v",
            "expected_exit_code": "nonzero (!= 0)",
            "actual_exit_code": failure_proc.returncode,
            "input": "approve() once, then deliberately assert stub.call_count == 2",
            "expected_vs_actual": actual_failure_summary,
            "passed_expectation_of_failure": (
                failure_proc.returncode != 0
                and "AssertionError" in failure_output
                and "1 != 2" in failure_output
            ),
            "output": failure_output,
        },
    }

    evidence_json_path = WORK_DIR / "evidence.json"
    evidence_json_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# R49-T001 Verification Evidence",
        "",
        "## Tool and Runtime Versions",
        "",
        f"- Python: `{python_version}`",
        f"- Test tool: `Python stdlib unittest ({python_version})`",
        f"- Platform: `{platform.platform()}`",
        "",
        "## Unit Test Discovery",
        "",
        "- Command: `python3 -m unittest discover -s 03-GettingStarted/14-sampling/applied-labs/r49-t001 -p \"test_*.py\"`",
        f"- Exit code: `{unittest_proc.returncode}`",
        f"- Test count: `{test_count}`",
        "",
        "```text",
        unittest_output,
        "```",
        "",
        "## Fresh-Process Scenario Matrix",
        "",
        "| Scenario | Input | Expected Output | Actual Output | Exit Code |",
        "| --- | --- | --- | --- | --- |",
    ]

    for s in scenarios:
        md_lines.append(
            f"| `{s['scenario']}` | `{s['input']}` | `{json.dumps(s['expected_output'])}` | `{json.dumps(s['actual_output'])}` | `{s['exit_code']}` |"
        )

    md_lines.extend(
        [
            f"| `deliberate_failure_check` | `{evidence['deliberate_failure_check']['input']}` | Nonzero exit (`!= 0`), `AssertionError` with `1 != 2` | Exit `{failure_proc.returncode}`, `{actual_failure_summary}` | `{failure_proc.returncode}` |",
            "",
            "## Deliberate Failure Check Output",
            "",
            "- Command: `python3 work/R49-T001/deliberate_failure_check.py -v`",
            f"- Exit code: `{failure_proc.returncode}` (verified nonzero)",
            "",
            "```text",
            failure_output,
            "```",
            "",
            "## CLI Example Output",
            "",
            "- Command: `python3 03-GettingStarted/14-sampling/applied-labs/r49-t001/example.py`",
            f"- Exit code: `{example_proc.returncode}`",
            "",
            "```json",
            json.dumps(example_output, indent=2),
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
