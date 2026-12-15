# R49-T007 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 03-GettingStarted/04-vscode/applied-labs/r49-t007 -p "test_*.py"`
- Exit code: `0`
- Test count: `5`

## Fresh-Process Scenario Matrix

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `worked_example_redacted` | `WORKED_EXAMPLE_INPUT (command='python', args=['-m','server','--port','8000'], env keys API_KEY/MODE)` | `{"ok": true, "command": "python", "args": ["-m", "server", "--port", "8000"], "environment_keys": ["API_KEY", "MODE"], "environment_values_redacted": true, "secret_leaked": false}` | `{"ok": true, "command": "python", "args": ["-m", "server", "--port", "8000"], "environment_keys": ["API_KEY", "MODE"], "environment_values_redacted": true, "secret_leaked": false}` | `0` |
| `missing_command_rejected` | `{'args': ['-m', 'server'], 'env': {}}` | `{"ok": false, "error_code": "INVALID_COMMAND"}` | `{"ok": false, "error_code": "INVALID_COMMAND"}` | `0` |
| `string_args_rejected` | `{'command': 'python', 'args': '-m server --port 8000', 'env': {}}` | `{"ok": false, "error_code": "INVALID_ARGS"}` | `{"ok": false, "error_code": "INVALID_ARGS"}` | `0` |
| `argument_boundaries_preserved` | `{'command': 'python', 'args': ['--label', 'hello world'], 'env': {}}` | `{"ok": true, "args": ["--label", "hello world"]}` | `{"ok": true, "args": ["--label", "hello world"]}` | `0` |
| `no_process_launched` | `Spy subprocess.run, subprocess.Popen, os.system` | `{"run_calls": 0, "popen_calls": 0, "system_calls": 0}` | `{"run_calls": 0, "popen_calls": 0, "system_calls": 0}` | `0` |
| `deliberate_failure_check` | `command == 'node'` | Nonzero exit, `'python' != 'node'` | Exit `1`, `AssertionError: 'python' != 'node'` | `1` |
