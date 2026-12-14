"""Unit tests for R49-T008 failure isolation and next-request recovery."""

from __future__ import annotations

import copy
import unittest
from typing import List, Tuple

import example

INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2, 5, 3),
    ("multiply", -3, -4, 12),
)


class FailureIsolationAndRecoveryTests(unittest.TestCase):
    """Verify allowlist dispatch, missing-data errors, isolation, and recovery."""

    def test_normal_add_and_multiply(self) -> None:
        add_resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(add_resp["ok"])
        self.assertEqual(add_resp["result"], 5)

        mul_resp = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(mul_resp["ok"])
        self.assertEqual(mul_resp["result"], 6)

    def test_independent_expected_result_table(self) -> None:
        for tool, a, b, expected in INDEPENDENT_EXPECTED_TABLE:
            resp = example.dispatch_tool_call(
                {"tool": tool, "arguments": {"a": a, "b": b}}
            )
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], expected)

    def test_missing_a_and_missing_b_are_rejected_without_defaulting(self) -> None:
        missing_b = example.dispatch_tool_call(example.INVALID_MISSING_B_REQUEST)
        self.assertFalse(missing_b["ok"])
        self.assertTrue(missing_b["is_error"])
        self.assertIsNone(missing_b["result"])
        self.assertEqual(missing_b["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("b", missing_b["error"]["message"])

        missing_a = example.dispatch_tool_call({"tool": "add", "arguments": {"b": 3}})
        self.assertFalse(missing_a["ok"])
        self.assertEqual(missing_a["error"]["code"], "VALIDATION_ERROR")
        self.assertIn("a", missing_a["error"]["message"])

    def test_unknown_tool_string_bool_and_extra_args_rejected(self) -> None:
        for req, code in (
            ({"tool": "subtract", "arguments": {"a": 2, "b": 3}}, "UNKNOWN_TOOL"),
            ({"tool": "add", "arguments": {"a": "2", "b": 3}}, "VALIDATION_ERROR"),
            ({"tool": "add", "arguments": {"a": True, "b": 3}}, "VALIDATION_ERROR"),
            ({"tool": "add", "arguments": {"a": float("nan"), "b": 1}}, "VALIDATION_ERROR"),
            ({"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}, "VALIDATION_ERROR"),
        ):
            resp = example.dispatch_tool_call(req)
            self.assertFalse(resp["ok"])
            self.assertTrue(resp["is_error"])
            self.assertIsNone(resp["result"])
            self.assertEqual(resp["error"]["code"], code)

    def test_failure_isolation_and_recovery_sequence_with_spy_registry(self) -> None:
        executed: List[str] = []

        def spy_add(a: example.Number, b: example.Number) -> example.Number:
            executed.append("add")
            return example._tool_add(a, b)

        def spy_multiply(a: example.Number, b: example.Number) -> example.Number:
            executed.append("multiply")
            return example._tool_multiply(a, b)

        spy_registry = {"add": spy_add, "multiply": spy_multiply}

        bad_req = copy.deepcopy(example.INVALID_MISSING_B_REQUEST)
        good_req = copy.deepcopy(example.RECOVERY_VALID_REQUEST)
        good_snapshot = copy.deepcopy(good_req)

        failed = example.dispatch_tool_call(bad_req, registry=spy_registry)
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(executed, [])

        recovered = example.dispatch_tool_call(good_req, registry=spy_registry)
        self.assertTrue(recovered["ok"])
        self.assertEqual(recovered["result"], 5)
        self.assertEqual(executed, ["add"])
        self.assertEqual(good_req, good_snapshot)


if __name__ == "__main__":
    unittest.main()
