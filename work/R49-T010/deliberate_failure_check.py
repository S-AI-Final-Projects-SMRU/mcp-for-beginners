"""Deliberate wrong-result failure check for R49-T010."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = REPO_ROOT / "01-CoreConcepts" / "applied-labs" / "r49-t010"
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongNegotiationTest(unittest.TestCase):
    """Intentional mismatch: expects {'tools', 'resources'} when negotiated set is {'tools'}."""

    def test_deliberate_wrong_expected_negotiated_set(self) -> None:
        actual = example.negotiate_capabilities(
            example.CLIENT_CAPABILITIES,
            example.SERVER_CAPABILITIES,
        )
        self.assertEqual(actual, {"tools", "resources"})


if __name__ == "__main__":
    unittest.main()
