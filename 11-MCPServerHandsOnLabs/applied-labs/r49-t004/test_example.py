"""Unit tests for the R49-T004 state-traced JSON tool dispatch fixture."""

from __future__ import annotations

import copy
import json
import unittest
from typing import Dict, List, Tuple

import example

# Independent expected-result table (never computed via example.py helpers).
INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2, 5, 3),
    ("multiply", -3, -4, 12),
)


class TracedToolDispatchTests(unittest.TestCase):
    """Verify allowlist dispatch, intermediate states, invariants, and boundaries."""

    def _assert_error_envelope(
        self,
        response: Dict[str, object],
        *,
        expected_code: str,
    ) -> None:
        self.assertFalse(response["ok"])
        self.assertTrue(response["is_error"])
        self.assertIsNone(response["result"])
        error = response["error"]
        self.assertIsInstance(error, dict)
        self.assertEqual(error["code"], expected_code)
        self.assertTrue(error["message"])
        example.verify_trace_invariant(response)
        json.dumps(response)

    def test_normal_add_and_multiply_with_trace_and_invariant(self) -> None:
        add_resp = example.dispatch_with_trace(
            {"tool": "add", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(add_resp["ok"])
        self.assertEqual(add_resp["result"], 5)
        self.assertEqual(
            [s["stage"] for s in add_resp["intermediate_states"]],
            [
                "request_received",
                "tool_allowlist_checked",
                "arguments_validated",
                "calculation_performed",
                "result_produced",
            ],
        )
        example.verify_trace_invariant(add_resp)

        mul_resp = example.dispatch_with_trace(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(mul_resp["ok"])
        self.assertEqual(mul_resp["result"], 6)
        example.verify_trace_invariant(mul_resp)

    def test_independent_expected_result_table(self) -> None:
        for tool, a, b, expected in INDEPENDENT_EXPECTED_TABLE:
            resp = example.dispatch_with_trace(
                {"tool": tool, "arguments": {"a": a, "b": b}}
            )
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], expected)
            example.verify_trace_invariant(resp)

    def test_boundary_zero_negative_decimal_and_large_numbers(self) -> None:
        cases = [
            ({"tool": "add", "arguments": {"a": 0, "b": 0}}, 0),
            ({"tool": "add", "arguments": {"a": -2, "b": 5}}, 3),
            ({"tool": "add", "arguments": {"a": -2.5, "b": 4.0}}, 1.5),
            ({"tool": "multiply", "arguments": {"a": 10**12, "b": 3}}, 3 * 10**12),
        ]
        for req, expected in cases:
            resp = example.dispatch_with_trace(req)
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], expected)
            example.verify_trace_invariant(resp)

    def test_invariant_fails_if_final_result_is_tampered_without_updating_state(self) -> None:
        resp = example.dispatch_with_trace(
            {"tool": "add", "arguments": {"a": 2, "b": 3}}
        )
        tampered = copy.deepcopy(resp)
        tampered["result"] = 999  # calculation_performed still records computed_result=5

        with self.assertRaises(example.InvariantViolationError):
            example.verify_trace_invariant(tampered)

    def test_failure_cases_and_invalid_structures(self) -> None:
        unknown = example.dispatch_with_trace(
            {"tool": "subtract", "arguments": {"a": 2, "b": 3}}
        )
        self._assert_error_envelope(unknown, expected_code="UNKNOWN_TOOL")

        string_arg = example.dispatch_with_trace(
            {"tool": "add", "arguments": {"a": "2", "b": 3}}
        )
        self._assert_error_envelope(string_arg, expected_code="VALIDATION_ERROR")

        bool_arg = example.dispatch_with_trace(
            {"tool": "add", "arguments": {"a": True, "b": 3}}
        )
        self._assert_error_envelope(bool_arg, expected_code="VALIDATION_ERROR")

        missing_arg = example.dispatch_with_trace({"tool": "add", "arguments": {"a": 2}})
        self._assert_error_envelope(missing_arg, expected_code="VALIDATION_ERROR")

        extra_arg = example.dispatch_with_trace(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}
        )
        self._assert_error_envelope(extra_arg, expected_code="VALIDATION_ERROR")

        bad_struct = example.dispatch_with_trace({"tool": "add", "arguments": [2, 3]})
        self._assert_error_envelope(bad_struct, expected_code="VALIDATION_ERROR")

    def test_failed_calls_never_execute_any_tool(self) -> None:
        executed: List[str] = []

        def spy_add(a: example.Number, b: example.Number) -> example.Number:
            executed.append("add")
            return example._tool_add(a, b)

        def spy_multiply(a: example.Number, b: example.Number) -> example.Number:
            executed.append("multiply")
            return example._tool_multiply(a, b)

        spy_registry = {"add": spy_add, "multiply": spy_multiply}

        for req in (
            {"tool": "divide", "arguments": {"a": 6, "b": 2}},
            {"tool": "add", "arguments": {"a": "2", "b": 3}},
            {"tool": "add", "arguments": {"a": True, "b": 3}},
            {"tool": "add", "arguments": {"a": 2}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "extra": 1}},
        ):
            resp = example.dispatch_with_trace(req, registry=spy_registry)
            self.assertFalse(resp["ok"])
            example.verify_trace_invariant(resp)

        self.assertEqual(executed, [])


if __name__ == "__main__":
    unittest.main()
