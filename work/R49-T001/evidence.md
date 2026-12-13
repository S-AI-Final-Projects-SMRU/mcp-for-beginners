# R49-T001 Verification Evidence

## Tool and Runtime Versions

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 03-GettingStarted/14-sampling/applied-labs/r49-t001 -p "test_*.py"`
- Exit code: `0`
- Test count: `8`

```text
test_approve_while_pending_invokes_stub_once_and_completes (test_example.SamplingConsentMachineTests.test_approve_while_pending_invokes_stub_once_and_completes) ... ok
test_conflicting_approval_after_denial_is_rejected_without_stub_call (test_example.SamplingConsentMachineTests.test_conflicting_approval_after_denial_is_rejected_without_stub_call) ... ok
test_conflicting_denial_after_completion_is_rejected_without_extra_call (test_example.SamplingConsentMachineTests.test_conflicting_denial_after_completion_is_rejected_without_extra_call) ... ok
test_demo_runner_is_deterministic (test_example.SamplingConsentMachineTests.test_demo_runner_is_deterministic) ... ok
test_deny_while_pending_never_invokes_stub (test_example.SamplingConsentMachineTests.test_deny_while_pending_never_invokes_stub) ... ok
test_initial_state_is_pending_with_zero_stub_calls (test_example.SamplingConsentMachineTests.test_initial_state_is_pending_with_zero_stub_calls) ... ok
test_repeated_approval_after_completion_is_rejected_without_extra_call (test_example.SamplingConsentMachineTests.test_repeated_approval_after_completion_is_rejected_without_extra_call) ... ok
test_repeated_denial_is_rejected_without_stub_call (test_example.SamplingConsentMachineTests.test_repeated_denial_is_rejected_without_stub_call) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.000s

OK
```

## Fresh-Process Scenario Matrix

| Scenario | Input | Expected Output | Actual Output | Exit Code |
| --- | --- | --- | --- | --- |
| `normal_approval` | `DEFAULT_FIXTURE_REQUEST -> approve()` | `{"initial_state": "pending", "final_state": "completed", "decision": "approve", "stub_call_count": 1, "response_model": "local-stub-model", "response_stop_reason": "endTurn"}` | `{"initial_state": "pending", "final_state": "completed", "decision": "approve", "stub_call_count": 1, "response_model": "local-stub-model", "response_stop_reason": "endTurn"}` | `0` |
| `normal_denial` | `DEFAULT_FIXTURE_REQUEST -> deny()` | `{"initial_state": "pending", "final_state": "denied", "decision": "deny", "stub_call_count": 0, "response": null}` | `{"initial_state": "pending", "final_state": "denied", "decision": "deny", "stub_call_count": 0, "response": null}` | `0` |
| `boundary_repeated_approval` | `DEFAULT_FIXTURE_REQUEST -> approve() -> approve()` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "completed", "stub_call_count": 1}` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "completed", "stub_call_count": 1}` | `0` |
| `boundary_repeated_denial` | `DEFAULT_FIXTURE_REQUEST -> deny() -> deny()` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "denied", "stub_call_count": 0}` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "denied", "stub_call_count": 0}` | `0` |
| `boundary_conflicting_deny_after_approve` | `DEFAULT_FIXTURE_REQUEST -> approve() -> deny()` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "completed", "decision": "approve", "stub_call_count": 1}` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "completed", "decision": "approve", "stub_call_count": 1}` | `0` |
| `boundary_conflicting_approve_after_deny` | `DEFAULT_FIXTURE_REQUEST -> deny() -> approve()` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "denied", "decision": "deny", "stub_call_count": 0, "response": null}` | `{"rejected_with": "InvalidConsentTransitionError", "final_state": "denied", "decision": "deny", "stub_call_count": 0, "response": null}` | `0` |
| `deliberate_failure_check` | `approve() once, then deliberately assert stub.call_count == 2` | Nonzero exit (`!= 0`), `AssertionError` with `1 != 2` | Exit `1`, `AssertionError: 1 != 2` | `1` |

## Deliberate Failure Check Output

- Command: `python3 work/R49-T001/deliberate_failure_check.py -v`
- Exit code: `1` (verified nonzero)

```text
test_deliberate_wrong_expected_stub_call_count (__main__.DeliberateWrongExpectationTest.test_deliberate_wrong_expected_stub_call_count) ... FAIL

======================================================================
FAIL: test_deliberate_wrong_expected_stub_call_count (__main__.DeliberateWrongExpectationTest.test_deliberate_wrong_expected_stub_call_count)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/strt56/Desktop/new/mcp-for-beginners/work/R49-T001/deliberate_failure_check.py", line 28, in test_deliberate_wrong_expected_stub_call_count
    self.assertEqual(stub.call_count, 2)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
AssertionError: 1 != 2

----------------------------------------------------------------------
Ran 1 test in 0.000s

FAILED (failures=1)
```

## CLI Example Output

- Command: `python3 03-GettingStarted/14-sampling/applied-labs/r49-t001/example.py`
- Exit code: `0`

```json
{
  "approve_flow": {
    "initial_state": "pending",
    "request_id": "req-blog-summary-001",
    "server_name": "blog-server",
    "model_hint": "gpt-5.1",
    "state": "completed",
    "decision": "approve",
    "stub_call_count": 1,
    "history": [
      "pending",
      "completed"
    ],
    "response": {
      "role": "assistant",
      "text": "Deterministic stub abstract: Python was named after Monty Python's Flying Circus rather than the snake.",
      "model": "local-stub-model",
      "stop_reason": "endTurn"
    },
    "denial_reason": null
  },
  "deny_flow": {
    "initial_state": "pending",
    "request_id": "req-blog-summary-001",
    "server_name": "blog-server",
    "model_hint": "gpt-5.1",
    "state": "denied",
    "decision": "deny",
    "stub_call_count": 0,
    "history": [
      "pending",
      "denied"
    ],
    "response": null,
    "denial_reason": "User declined sampling request in client prompt."
  }
}
```
