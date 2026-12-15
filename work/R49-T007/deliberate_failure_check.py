"""Deliberate wrong-result failure check for R49-T007."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "04-vscode" / "applied-labs" / "r49-t007"
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongOutputTest(unittest.TestCase):
    """Intentional mismatch: expects wrong command name 'node' instead of 'python'."""

    def test_deliberate_wrong_expected_command(self) -> None:
        actual = example.validate_launch_config(example.WORKED_EXAMPLE_INPUT)
        self.assertEqual(actual["command"], "node")


if __name__ == "__main__":
    unittest.main()
