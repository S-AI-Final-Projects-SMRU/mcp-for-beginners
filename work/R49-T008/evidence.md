# R49-T008 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/03-Setup/applied-labs/r49-t008 -p "test_*.py"`
- Exit code: `0`
- Test count: `5`

## Independent Expected-Result Comparison

| Tool | a | b | Expected | Actual | Matched |
| --- | ---: | ---: | ---: | ---: | --- |
| `add` | `2` | `3` | `5` | `5` | `True` |
| `multiply` | `2` | `3` | `6` | `6` | `True` |
| `add` | `0` | `0` | `0` | `0` | `True` |
| `add` | `-2` | `5` | `3` | `3` | `True` |
| `multiply` | `-3` | `-4` | `12` | `12` | `True` |

## Fresh-Process Scenario Probes

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `failure_isolation_and_recovery` | `INVALID_MISSING_B_REQUEST then RECOVERY_VALID_REQUEST with spy registry` | `{"failed_ok": false, "failed_code": "VALIDATION_ERROR", "executed_after_failure": [], "recovered_ok": true, "recovered_result": 5, "executed_after_recovery": ["add"]}` | `{"failed_ok": false, "failed_code": "VALIDATION_ERROR", "executed_after_failure": [], "recovered_ok": true, "recovered_result": 5, "executed_after_recovery": ["add"]}` | `0` |
| `missing_a_and_unknown_tool` | `add(b=3) and subtract(2, 3)` | `{"missing_a_code": "VALIDATION_ERROR", "unknown_code": "UNKNOWN_TOOL"}` | `{"missing_a_code": "VALIDATION_ERROR", "unknown_code": "UNKNOWN_TOOL"}` | `0` |
| `deliberate_failure_check` | `add(2, 3) == 999` | Nonzero exit, `5 != 999` | Exit `1`, `AssertionError: 5 != 999` | `1` |
