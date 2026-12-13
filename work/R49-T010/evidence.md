# R49-T010 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 01-CoreConcepts/applied-labs/r49-t010 -p "test_*.py"`
- Exit code: `0`
- Test count: `9`

## Fresh-Process Scenario & Applied-Question Checks

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `q1_predict_negotiated_set` | `{'tools', 'resources'} & {'tools', 'prompts'}` | `{"negotiated": ["tools"]}` | `{"negotiated": ["tools"]}` | `0` |
| `q2_diagnose_resources_rejection` | `invoke_capability('resources', {'tools'}, spy)` | `{"ok": false, "error_code": "CAPABILITY_NOT_NEGOTIATED", "dispatcher_calls": []}` | `{"ok": false, "error_code": "CAPABILITY_NOT_NEGOTIATED", "dispatcher_calls": []}` | `0` |
| `q3_boundary_policy_and_isolation` | `invoke('resources') then invoke('tools') with spy` | `{"unsupported_calls": 0, "supported_calls": 1, "tools_ok": true, "tools_result": "tool executed"}` | `{"unsupported_calls": 0, "supported_calls": 1, "tools_ok": true, "tools_result": "tool executed"}` | `0` |
| `empty_capability_set_boundary` | `negotiate_capabilities(set(), {'tools'})` | `{"negotiated": []}` | `{"negotiated": []}` | `0` |
| `deliberate_failure_check` | `{'tools'} == {'tools', 'resources'}` | Nonzero exit, `AssertionError` | Exit `1`, `AssertionError: Items in the second set but not the first:` | `1` |
