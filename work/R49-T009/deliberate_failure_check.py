"""Deliberate wrong-result failure check for R49-T009."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "12-mcp-hosts" / "applied-labs" / "r49-t009"
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongOutputTest(unittest.TestCase):
    """Intentional mismatch: expects 999 args when VALID_CONFIG has 4 args."""

    def test_deliberate_wrong_expected_arg_count(self) -> None:
        actual = example.validate_launch_config(example.VALID_CONFIG)
        self.assertEqual(len(actual["args"]), 999)


if __name__ == "__main__":
    unittest.main()
