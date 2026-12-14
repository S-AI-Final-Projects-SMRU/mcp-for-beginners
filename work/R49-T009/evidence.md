# R49-T009 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 03-GettingStarted/12-mcp-hosts/applied-labs/r49-t009 -p "test_*.py"`
- Exit code: `0`
- Test count: `5`

## Three-Configuration Comparison

| Size | Valid | Arg Count | Env Key Count | Values Redacted | Process Launched |
| --- | --- | ---: | ---: | --- | --- |
| `small` | `True` | `2` | `1` | `True` | `False` |
| `medium` | `True` | `4` | `2` | `True` | `False` |
| `large` | `True` | `8` | `4` | `True` | `False` |

## Fresh-Process Scenario Matrix

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `valid_config_redacted` | `VALID_CONFIG` | `{"ok": true, "command": "python", "args": ["-m", "server", "--port", "8000"], "environment_keys": ["API_KEY", "MODE"], "environment_values_redacted": true, "process_launched": false, "secret_leaked": false}` | `{"ok": true, "command": "python", "args": ["-m", "server", "--port", "8000"], "environment_keys": ["API_KEY", "MODE"], "environment_values_redacted": true, "process_launched": false, "secret_leaked": false}` | `0` |
| `missing_command_rejected` | `{'args': ['-m', 'server'], 'env': {}}` | `{"ok": false, "process_launched": false, "error_code": "INVALID_COMMAND"}` | `{"ok": false, "process_launched": false, "error_code": "INVALID_COMMAND"}` | `0` |
| `string_args_rejected` | `{'command': 'python', 'args': '-m server', 'env': {}}` | `{"ok": false, "process_launched": false, "error_code": "INVALID_ARGS"}` | `{"ok": false, "process_launched": false, "error_code": "INVALID_ARGS"}` | `0` |
| `no_process_launched` | `Spy subprocess.run, subprocess.Popen, os.system` | `{"run_calls": 0, "popen_calls": 0, "system_calls": 0}` | `{"run_calls": 0, "popen_calls": 0, "system_calls": 0}` | `0` |
| `deliberate_failure_check` | `len(args) == 999` | Nonzero exit, `4 != 999` | Exit `1`, `AssertionError: 4 != 999` | `1` |
