"""Deliberate failure check for R49-T001.

Runs a ``unittest`` assertion with a deliberately wrong expected stub call count
so callers can verify that failures genuinely produce a nonzero exit code.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
LAB_DIR = REPO_ROOT / "03-GettingStarted" / "14-sampling" / "applied-labs" / "r49-t001"
sys.path.insert(0, str(LAB_DIR))

import example  # noqa: E402


class DeliberateWrongExpectationTest(unittest.TestCase):
    """Intentional mismatch: expects 2 stub calls when approve() invokes 1."""

    def test_deliberate_wrong_expected_stub_call_count(self) -> None:
        stub = example.DeterministicModelStub()
        machine = example.SamplingConsentMachine(example.DEFAULT_FIXTURE_REQUEST, stub)
        machine.approve()
        # Deliberately wrong expected result (actual is 1, expected here is 2).
        self.assertEqual(stub.call_count, 2)


if __name__ == "__main__":
    unittest.main()
