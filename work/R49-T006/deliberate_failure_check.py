"""Deliberate wrong-result failure check for R49-T006."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = (
    REPO_ROOT
    / "11-MCPServerHandsOnLabs"
    / "05-MCP-Server"
    / "applied-labs"
    / "r49-t006"
)
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongResultTest(unittest.TestCase):
    """Intentional mismatch: expects 999 when refactored_dispatch(add(2, 3)) returns 5."""

    def test_deliberate_wrong_expected_add_result(self) -> None:
        response = example.refactored_dispatch(
            {"tool": "add", "arguments": {"a": 2, "b": 3}}
        )
        self.assertEqual(response["result"], 999)


if __name__ == "__main__":
    unittest.main()
