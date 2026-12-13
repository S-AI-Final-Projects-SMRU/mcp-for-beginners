"""Unit tests for the R49-T007 local MCP launch-configuration validator."""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from unittest import mock

import example


class LaunchConfigValidatorTests(unittest.TestCase):
    """Verify command, args boundary, env redaction, and no-process-launch rules."""

    def test_worked_example_matches_expected_output_exactly(self) -> None:
        actual = example.validate_launch_config(example.WORKED_EXAMPLE_INPUT)
        self.assertEqual(actual, example.WORKED_EXAMPLE_EXPECTED_OUTPUT)
        serialized = json.dumps(actual)
        self.assertNotIn("secret-example-value", serialized)
        self.assertNotIn("development", serialized)

    def test_missing_and_empty_command_fail(self) -> None:
        missing = example.validate_launch_config({"args": ["-m", "server"], "env": {}})
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["error"]["code"], "INVALID_COMMAND")

        empty = example.validate_launch_config(
            {"command": "   ", "args": ["-m", "server"], "env": {}}
        )
        self.assertFalse(empty["ok"])
        self.assertEqual(empty["error"]["code"], "INVALID_COMMAND")

    def test_args_validation_and_boundary_preservation(self) -> None:
        string_args = example.validate_launch_config(
            {"command": "python", "args": "-m server --port 8000", "env": {}}
        )
        self.assertFalse(string_args["ok"])
        self.assertEqual(string_args["error"]["code"], "INVALID_ARGS")

        non_str_arg = example.validate_launch_config(
            {"command": "python", "args": ["-m", 8000], "env": {}}
        )
        self.assertFalse(non_str_arg["ok"])
        self.assertEqual(non_str_arg["error"]["code"], "INVALID_ARGS")

        missing_args = example.validate_launch_config({"command": "python", "env": {}})
        self.assertFalse(missing_args["ok"])
        self.assertEqual(missing_args["error"]["code"], "MISSING_ARGS")

        spaced_args = example.validate_launch_config(
            {"command": "python", "args": ["--label", "hello world", "--port", "8000"], "env": {}}
        )
        self.assertTrue(spaced_args["ok"])
        self.assertEqual(spaced_args["args"], ["--label", "hello world", "--port", "8000"])

    def test_env_validation_and_secret_redaction_on_errors(self) -> None:
        valid_empty = example.validate_launch_config(
            {"command": "python", "args": ["-m", "server"], "env": {}}
        )
        self.assertTrue(valid_empty["ok"])
        self.assertEqual(valid_empty["environment_keys"], [])
        self.assertTrue(valid_empty["environment_values_redacted"])

        invalid_env = example.validate_launch_config(
            {"command": "python", "args": ["-m", "server"], "env": ["API_KEY"]}
        )
        self.assertFalse(invalid_env["ok"])
        self.assertEqual(invalid_env["error"]["code"], "INVALID_ENV")

        bad_val = example.validate_launch_config(
            {
                "command": "python",
                "args": ["-m", "server"],
                "env": {"API_KEY": 12345},
            }
        )
        self.assertFalse(bad_val["ok"])
        self.assertEqual(bad_val["error"]["code"], "INVALID_ENV")
        self.assertNotIn("12345", json.dumps(bad_val))

    def test_validator_never_launches_processes(self) -> None:
        with (
            mock.patch.object(subprocess, "run") as spy_run,
            mock.patch.object(subprocess, "Popen") as spy_popen,
            mock.patch.object(os, "system") as spy_system,
        ):
            example.validate_launch_config(example.WORKED_EXAMPLE_INPUT)
            example.validate_launch_config({"args": "bad"})
            self.assertEqual(spy_run.call_count, 0)
            self.assertEqual(spy_popen.call_count, 0)
            self.assertEqual(spy_system.call_count, 0)


if __name__ == "__main__":
    unittest.main()
