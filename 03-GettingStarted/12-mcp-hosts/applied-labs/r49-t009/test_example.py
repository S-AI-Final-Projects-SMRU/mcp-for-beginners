"""Unit tests for the R49-T009 MCP host launch-configuration validator."""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from unittest import mock

import example


class HostLaunchValidatorTests(unittest.TestCase):
    """Verify validation, redaction, no-process-launch, and 3-config comparison."""

    def test_valid_config_matches_expected_output_and_redacts_secrets(self) -> None:
        actual = example.validate_launch_config(example.VALID_CONFIG)
        self.assertEqual(actual, example.EXPECTED_VALID_OUTPUT)
        serialized = json.dumps(actual)
        self.assertNotIn("local-secret-placeholder", serialized)
        self.assertNotIn("development", serialized)
        self.assertFalse(actual["process_launched"])

    def test_command_and_args_validation(self) -> None:
        self.assertEqual(
            example.validate_launch_config({"args": ["-m", "server"], "env": {}})["error"]["code"],
            "INVALID_COMMAND",
        )
        self.assertEqual(
            example.validate_launch_config({"command": "   ", "args": ["-m", "server"], "env": {}})["error"]["code"],
            "INVALID_COMMAND",
        )
        self.assertEqual(
            example.validate_launch_config({"command": "python", "args": "-m server", "env": {}})["error"]["code"],
            "INVALID_ARGS",
        )
        self.assertEqual(
            example.validate_launch_config({"command": "python", "args": ["-m", 8000], "env": {}})["error"]["code"],
            "INVALID_ARGS",
        )

    def test_env_validation_and_secret_redaction_on_errors(self) -> None:
        bad_env = example.validate_launch_config(
            {"command": "python", "args": ["-m", "server"], "env": ["API_KEY"]}
        )
        self.assertEqual(bad_env["error"]["code"], "INVALID_ENV")

        bad_key = example.validate_launch_config(
            {"command": "python", "args": ["-m", "server"], "env": {"1BAD": "secret-val"}}
        )
        self.assertEqual(bad_key["error"]["code"], "INVALID_ENV")
        self.assertNotIn("secret-val", json.dumps(bad_key))

        bad_val = example.validate_launch_config(
            {"command": "python", "args": ["-m", "server"], "env": {"API_KEY": 999}}
        )
        self.assertEqual(bad_val["error"]["code"], "INVALID_ENV")
        self.assertNotIn("999", json.dumps(bad_val))

    def test_three_controlled_configurations_comparison(self) -> None:
        rows = example.compare_controlled_configurations()
        self.assertEqual(
            rows,
            [
                {
                    "size": "small",
                    "ok": True,
                    "arg_count": 2,
                    "env_key_count": 1,
                    "environment_values_redacted": True,
                    "process_launched": False,
                },
                {
                    "size": "medium",
                    "ok": True,
                    "arg_count": 4,
                    "env_key_count": 2,
                    "environment_values_redacted": True,
                    "process_launched": False,
                },
                {
                    "size": "large",
                    "ok": True,
                    "arg_count": 8,
                    "env_key_count": 4,
                    "environment_values_redacted": True,
                    "process_launched": False,
                },
            ],
        )

    def test_no_process_launched_spies_unused(self) -> None:
        with (
            mock.patch.object(subprocess, "run") as spy_run,
            mock.patch.object(subprocess, "Popen") as spy_popen,
            mock.patch.object(os, "system") as spy_system,
        ):
            example.validate_launch_config(example.VALID_CONFIG)
            example.compare_controlled_configurations()
            self.assertEqual(spy_run.call_count, 0)
            self.assertEqual(spy_popen.call_count, 0)
            self.assertEqual(spy_system.call_count, 0)


if __name__ == "__main__":
    unittest.main()
