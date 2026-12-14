# R49-T005 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t005 -p "test_*.py"`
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

## Fresh-Process Scenario & Dependency Probes

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `normal_local_adapter` | `add(2, 3) and multiply(2, 3) via DeterministicLocalAdapter` | `{"add": 5, "multiply": 6, "calls": [["add", 2, 3], ["multiply", 2, 3]]}` | `{"add": 5, "multiply": 6, "calls": [["add", 2, 3], ["multiply", 2, 3]]}` | `0` |
| `substitute_callable_injection` | `Inject custom callable into dispatch_tool_call` | `{"ok": true, "result": 100, "received": [["add", 2, 3]]}` | `{"ok": true, "result": 100, "received": [["add", 2, 3]]}` | `0` |
| `dependency_exception_handled` | `Inject failing dependency raising TimeoutError` | `{"ok": false, "is_error": true, "result": null, "error_code": "DEPENDENCY_ERROR"}` | `{"ok": false, "is_error": true, "result": null, "error_code": "DEPENDENCY_ERROR"}` | `0` |
| `invalid_calls_never_invoke_dependency` | `Unknown tool and string argument with DeterministicLocalAdapter` | `{"unknown_code": "UNKNOWN_TOOL", "string_code": "VALIDATION_ERROR", "adapter_calls": []}` | `{"unknown_code": "UNKNOWN_TOOL", "string_code": "VALIDATION_ERROR", "adapter_calls": []}` | `0` |
| `deliberate_failure_check` | `add(2, 3) == 999` | Nonzero exit, `5 != 999` | Exit `1`, `AssertionError: 5 != 999` | `1` |
