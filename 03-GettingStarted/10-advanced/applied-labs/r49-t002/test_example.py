"""Unit tests for the R49-T002 local JSON tool dispatch fixture."""

from __future__ import annotations

import json
import unittest
from typing import Dict, List

import example


class ToolDispatchTests(unittest.TestCase):
    """Verify allowlist dispatch, numeric/schema validation, and boundary behavior."""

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
        # Response must be strictly JSON-serializable.
        json.dumps(response)

    def test_valid_add_and_multiply(self) -> None:
        add_resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(add_resp["ok"])
        self.assertFalse(add_resp["is_error"])
        self.assertEqual(add_resp["result"], 5)
        self.assertIsNone(add_resp["error"])

        mul_resp = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3}}
        )
        self.assertTrue(mul_resp["ok"])
        self.assertFalse(mul_resp["is_error"])
        self.assertEqual(mul_resp["result"], 6)
        self.assertIsNone(mul_resp["error"])

    def test_smallest_valid_integer_boundary(self) -> None:
        resp = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 0, "b": 0}})
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["result"], 0)
        self.assertIs(type(resp["result"]), int)

    def test_negative_and_decimal_boundary_inputs(self) -> None:
        neg_resp = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": -3, "b": -4}}
        )
        self.assertTrue(neg_resp["ok"])
        self.assertEqual(neg_resp["result"], 12)

        dec_resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": -2.5, "b": 4.0}}
        )
        self.assertTrue(dec_resp["ok"])
        self.assertEqual(dec_resp["result"], 1.5)

    def test_non_finite_float_is_rejected(self) -> None:
        for bad_float in (float("nan"), float("inf"), float("-inf")):
            resp = example.dispatch_tool_call(
                {"tool": "add", "arguments": {"a": bad_float, "b": 1}}
            )
            self._assert_error_envelope(resp, expected_code="VALIDATION_ERROR")

    def test_unknown_tool_returns_structured_error(self) -> None:
        resp = example.dispatch_tool_call(
            {"tool": "subtract", "arguments": {"a": 2, "b": 3}}
        )
        self._assert_error_envelope(resp, expected_code="UNKNOWN_TOOL")

    def test_string_argument_is_rejected_without_coercion(self) -> None:
        resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": "2", "b": 3}}
        )
        self._assert_error_envelope(resp, expected_code="VALIDATION_ERROR")

    def test_boolean_argument_is_rejected_explicitly(self) -> None:
        for flag in (True, False):
            resp = example.dispatch_tool_call(
                {"tool": "multiply", "arguments": {"a": flag, "b": 3}}
            )
            self._assert_error_envelope(resp, expected_code="VALIDATION_ERROR")

    def test_missing_argument_is_rejected(self) -> None:
        resp = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2}})
        self._assert_error_envelope(resp, expected_code="VALIDATION_ERROR")

    def test_unexpected_extra_argument_is_rejected(self) -> None:
        resp = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}
        )
        self._assert_error_envelope(resp, expected_code="VALIDATION_ERROR")

    def test_failed_calls_never_execute_any_tool_or_fallback(self) -> None:
        executed: List[str] = []

        def spy_add(a: example.Number, b: example.Number) -> example.Number:
            executed.append("add")
            return example._tool_add(a, b)

        def spy_multiply(a: example.Number, b: example.Number) -> example.Number:
            executed.append("multiply")
            return example._tool_multiply(a, b)

        spy_registry = {"add": spy_add, "multiply": spy_multiply}

        invalid_requests = [
            {"tool": "divide", "arguments": {"a": 6, "b": 2}},
            {"tool": "add", "arguments": {"a": "2", "b": 3}},
            {"tool": "add", "arguments": {"a": True, "b": 3}},
            {"tool": "add", "arguments": {"a": 2}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "extra": 1}},
            {"tool": "", "arguments": {"a": 2, "b": 3}},
        ]

        for req in invalid_requests:
            resp = example.dispatch_tool_call(req, registry=spy_registry)
            self.assertFalse(resp["ok"])
            self.assertTrue(resp["is_error"])
            self.assertIsNone(resp["result"])

        self.assertEqual(executed, [])

    def test_fixture_runner_is_deterministic(self) -> None:
        self.assertEqual(example.run_fixture(), example.run_fixture())


if __name__ == "__main__":
    unittest.main()
