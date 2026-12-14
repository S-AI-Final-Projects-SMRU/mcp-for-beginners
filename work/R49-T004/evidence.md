# R49-T004 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/applied-labs/r49-t004 -p "test_*.py"`
- Exit code: `0`
- Test count: `6`

## Independent Expected-Result Comparison

| Tool | a | b | Expected | Actual | Matched |
| --- | ---: | ---: | ---: | ---: | --- |
| `add` | `2` | `3` | `5` | `5` | `True` |
| `multiply` | `2` | `3` | `6` | `6` | `True` |
| `add` | `0` | `0` | `0` | `0` | `True` |
| `add` | `-2` | `5` | `3` | `3` | `True` |
| `multiply` | `-3` | `-4` | `12` | `12` | `True` |

## Fresh-Process Scenario & Invariant Probes

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `normal_add_with_trace` | `{"tool": "add", "arguments": {"a": 2, "b": 3}}` | `{"ok": true, "result": 5, "stages": ["request_received", "tool_allowlist_checked", "arguments_validated", "calculation_performed", "result_produced"], "invariant_ok": true}` | `{"ok": true, "result": 5, "stages": ["request_received", "tool_allowlist_checked", "arguments_validated", "calculation_performed", "result_produced"], "invariant_ok": true}` | `0` |
| `boundary_large_and_zero` | `add(0, 0) and multiply(10**12, 3)` | `{"zero": 0, "large": 3000000000000, "invariant_ok": true}` | `{"zero": 0, "large": 3000000000000, "invariant_ok": true}` | `0` |
| `invariant_tampering_detected` | `Tamper result=999 while calculation_performed.computed_result=5` | `{"raised": "InvariantViolationError"}` | `{"raised": "InvariantViolationError"}` | `0` |
| `invalid_string_no_execution` | `{"tool": "add", "arguments": {"a": "2", "b": 3}}` | `{"ok": false, "error_code": "VALIDATION_ERROR", "executed_tools": [], "has_calculation_stage": false}` | `{"ok": false, "error_code": "VALIDATION_ERROR", "executed_tools": [], "has_calculation_stage": false}` | `0` |
| `deliberate_failure_check` | `add(2, 3) == 999` | Nonzero exit, `5 != 999` | Exit `1`, `AssertionError: 5 != 999` | `1` |
