"""Unit tests for R49-T006 baseline/refactored equivalence and failure isolation."""

from __future__ import annotations

import unittest
from unittest import mock
from typing import Any, Dict, List

import example


class BaselineAndRefactoredEquivalenceTests(unittest.TestCase):
    """Verify baseline_dispatch and refactored_dispatch produce identical results."""

    def test_valid_add_and_multiply_in_both(self) -> None:
        for req, expected in (
            ({"tool": "add", "arguments": {"a": 2, "b": 3}}, 5),
            ({"tool": "multiply", "arguments": {"a": 2, "b": 3}}, 6),
        ):
            base = example.baseline_dispatch(req)
            ref = example.refactored_dispatch(req)
            self.assertTrue(base["ok"])
            self.assertEqual(base["result"], expected)
            self.assertEqual(base, ref)

    def test_before_after_equivalence_across_all_cases(self) -> None:
        cases: List[Any] = [
            {"tool": "add", "arguments": {"a": 2, "b": 3}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3}},
            {"tool": "add", "arguments": {"a": 0, "b": 0}},
            {"tool": "add", "arguments": {"a": -2.5, "b": 4.0}},
            {"tool": "multiply", "arguments": {"a": -3, "b": -4}},
            {"tool": "subtract", "arguments": {"a": 2, "b": 3}},
            {"tool": "add", "arguments": {"a": "2", "b": 3}},
            {"tool": "add", "arguments": {"a": True, "b": 3}},
            {"tool": "add", "arguments": {"a": float("nan"), "b": 1}},
            {"tool": "add", "arguments": {"a": 2}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}},
            {"tool": "add", "arguments": [2, 3]},
            "not-a-mapping",
        ]
        for req in cases:
            base = example.baseline_dispatch(req)
            ref = example.refactored_dispatch(req)
            self.assertEqual(base, ref, f"Equivalence mismatch for {req!r}")

    def test_refactored_dispatch_uses_validate_tool_request(self) -> None:
        req = {"tool": "add", "arguments": {"a": 2, "b": 3}}
        with mock.patch.object(
            example,
            "validate_tool_request",
            wraps=example.validate_tool_request,
        ) as spy_validator:
            resp = example.refactored_dispatch(req)
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], 5)
            self.assertEqual(spy_validator.call_count, 1)

    def test_failure_isolation_in_both_baseline_and_refactored(self) -> None:
        invalid_requests = [
            {"tool": "divide", "arguments": {"a": 6, "b": 2}},
            {"tool": "add", "arguments": {"a": "2", "b": 3}},
            {"tool": "add", "arguments": {"a": True, "b": 3}},
            {"tool": "add", "arguments": {"a": 2}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "extra": 1}},
        ]

        for dispatch_fn in (example.baseline_dispatch, example.refactored_dispatch):
            executed: List[str] = []
            spy_registry = {
                "add": lambda a, b: (executed.append("add"), example._tool_add(a, b))[1],
                "multiply": lambda a, b: (executed.append("multiply"), example._tool_multiply(a, b))[1],
            }
            for req in invalid_requests:
                resp = dispatch_fn(req, registry=spy_registry)
                self.assertFalse(resp["ok"])
                self.assertTrue(resp["is_error"])
                self.assertIsNone(resp["result"])
            self.assertEqual(executed, [])


if __name__ == "__main__":
    unittest.main()
