"""Deliberate wrong-result failure check for R49-T008."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = REPO_ROOT / "11-MCPServerHandsOnLabs" / "03-Setup" / "applied-labs" / "r49-t008"
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongResultTest(unittest.TestCase):
    """Intentional mismatch: expects 999 when add(2, 3) returns 5."""

    def test_deliberate_wrong_expected_add_result(self) -> None:
        response = example.dispatch_tool_call(example.RECOVERY_VALID_REQUEST)
        self.assertEqual(response["result"], 999)


if __name__ == "__main__":
    unittest.main()
