# R49-T006 Verification Evidence

- Python: `Python 3.14.7`
- Test tool: `Python stdlib unittest (Python 3.14.7)`
- Platform: `macOS-27.2.1-arm64-arm-64bit-Mach-O`

## Unit Test Discovery

- Command: `python3 -m unittest discover -s 11-MCPServerHandsOnLabs/05-MCP-Server/applied-labs/r49-t006 -p "test_*.py"`
- Exit code: `0`
- Test count: `4`

## Independent & Before/After Equivalence Comparison

| Tool | a | b | Expected | Baseline | Refactored | Equivalent |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `add` | `2` | `3` | `5` | `5` | `5` | `True` |
| `multiply` | `2` | `3` | `6` | `6` | `6` | `True` |
| `add` | `0` | `0` | `0` | `0` | `0` | `True` |
| `add` | `-2.5` | `4.0` | `1.5` | `1.5` | `1.5` | `True` |
| `multiply` | `-3` | `-4` | `12` | `12` | `12` | `True` |

## Fresh-Process Scenario Probes

| Scenario | Input | Expected | Actual | Exit Code |
| --- | --- | --- | --- | --- |
| `normal_equivalence` | `add(2, 3) and multiply(2, 3) in baseline and refactored` | `{"add": 5, "multiply": 6, "equivalent": true}` | `{"add": 5, "multiply": 6, "equivalent": true}` | `0` |
| `extracted_validator_used` | `Verify refactored_dispatch invokes validate_tool_request` | `{"validator_calls": 1, "result": 5}` | `{"validator_calls": 1, "result": 5}` | `0` |
| `failure_isolation_equivalence` | `Unknown tool, string, bool, missing, extra args with spy registry` | `{"baseline_executed": [], "refactored_executed": [], "all_equivalent": true}` | `{"baseline_executed": [], "refactored_executed": [], "all_equivalent": true}` | `0` |
| `deliberate_failure_check` | `add(2, 3) == 999` | Nonzero exit, `5 != 999` | Exit `1`, `AssertionError: 5 != 999` | `1` |
