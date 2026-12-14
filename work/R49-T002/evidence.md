# R49-T002 Verification Evidence

## Tool and Runtime Versions

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Commands Executed

- `python3 -m unittest discover -s 03-GettingStarted/10-advanced/applied-labs/r49-t002 -p "test_*.py"`
- `python3 03-GettingStarted/10-advanced/applied-labs/r49-t002/example.py`
- `python3 work/R49-T002/run_checks.py`
- `python3 work/R49-T002/deliberate_failure_check.py -v`

## Unit Test Discovery

- Exit code: `0`
- Test count: `11`

```text
test_boolean_argument_is_rejected_explicitly (test_example.ToolDispatchTests.test_boolean_argument_is_rejected_explicitly) ... ok
test_failed_calls_never_execute_any_tool_or_fallback (test_example.ToolDispatchTests.test_failed_calls_never_execute_any_tool_or_fallback) ... ok
test_fixture_runner_is_deterministic (test_example.ToolDispatchTests.test_fixture_runner_is_deterministic) ... ok
test_missing_argument_is_rejected (test_example.ToolDispatchTests.test_missing_argument_is_rejected) ... ok
test_negative_and_decimal_boundary_inputs (test_example.ToolDispatchTests.test_negative_and_decimal_boundary_inputs) ... ok
test_non_finite_float_is_rejected (test_example.ToolDispatchTests.test_non_finite_float_is_rejected) ... ok
test_smallest_valid_integer_boundary (test_example.ToolDispatchTests.test_smallest_valid_integer_boundary) ... ok
test_string_argument_is_rejected_without_coercion (test_example.ToolDispatchTests.test_string_argument_is_rejected_without_coercion) ... ok
test_unexpected_extra_argument_is_rejected (test_example.ToolDispatchTests.test_unexpected_extra_argument_is_rejected) ... ok
test_unknown_tool_returns_structured_error (test_example.ToolDispatchTests.test_unknown_tool_returns_structured_error) ... ok
test_valid_add_and_multiply (test_example.ToolDispatchTests.test_valid_add_and_multiply) ... ok

----------------------------------------------------------------------
Ran 11 tests in 0.000s

OK
```

## Fresh-Process Scenario Matrix

| Scenario | Input | Expected Output | Actual Output | Exit Code |
| --- | --- | --- | --- | --- |
| `normal_add` | `{"tool": "add", "arguments": {"a": 2, "b": 3}}` | `{"ok": true, "is_error": false, "result": 5, "error": null}` | `{"ok": true, "is_error": false, "result": 5, "error": null}` | `0` |
| `normal_multiply` | `{"tool": "multiply", "arguments": {"a": 2, "b": 3}}` | `{"ok": true, "is_error": false, "result": 6, "error": null}` | `{"ok": true, "is_error": false, "result": 6, "error": null}` | `0` |
| `boundary_smallest_int` | `{"tool": "add", "arguments": {"a": 0, "b": 0}}` | `{"ok": true, "result": 0, "result_type": "int"}` | `{"ok": true, "result": 0, "result_type": "int"}` | `0` |
| `boundary_negative_and_decimal` | `add(-2.5, 4.0) and multiply(-3, -4)` | `{"add_result": 1.5, "multiply_result": 12}` | `{"add_result": 1.5, "multiply_result": 12}` | `0` |
| `invalid_unknown_tool` | `{"tool": "subtract", "arguments": {"a": 2, "b": 3}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "UNKNOWN_TOOL", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "UNKNOWN_TOOL", "executed_tools": []}` | `0` |
| `invalid_string_argument` | `{"tool": "add", "arguments": {"a": "2", "b": 3}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `0` |
| `invalid_boolean_argument` | `{"tool": "add", "arguments": {"a": True, "b": 3}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `0` |
| `invalid_missing_argument` | `{"tool": "add", "arguments": {"a": 2}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `0` |
| `invalid_extra_argument` | `{"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `0` |
| `invalid_nan_argument` | `{"tool": "add", "arguments": {"a": float("nan"), "b": 1}}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `{"ok": false, "is_error": true, "result": null, "error_code": "VALIDATION_ERROR", "executed_tools": []}` | `0` |
| `deliberate_failure_check` | `dispatch add(2, 3) and deliberately assert result == 999` | Nonzero exit (`!= 0`), `AssertionError` with `5 != 999` | Exit `1`, `AssertionError: 5 != 999` | `1` |

## Deliberate Failure Check Output

- Command: `python3 work/R49-T002/deliberate_failure_check.py -v`
- Exit code: `1` (verified nonzero)

```text
test_deliberate_wrong_expected_add_result (__main__.DeliberateWrongResultTest.test_deliberate_wrong_expected_add_result) ... FAIL

======================================================================
FAIL: test_deliberate_wrong_expected_add_result (__main__.DeliberateWrongResultTest.test_deliberate_wrong_expected_add_result)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/strt56/Desktop/new/mcp-for-beginners/work/R49-T002/deliberate_failure_check.py", line 27, in test_deliberate_wrong_expected_add_result
    self.assertEqual(response["result"], 999)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 5 != 999

----------------------------------------------------------------------
Ran 1 test in 0.003s

FAILED (failures=1)
```
