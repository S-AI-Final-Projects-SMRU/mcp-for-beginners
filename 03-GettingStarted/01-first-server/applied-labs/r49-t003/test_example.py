"""Unit tests for the R49-T003 local JSON tool dispatch fixture."""

from __future__ import annotations

import json
import unittest
from typing import Dict, List, Tuple

import example

# Independent expected-result table (never computed via example.py helpers).
INDEPENDENT_EXPECTED_TABLE: Tuple[Tuple[str, float, float, float], ...] = (
    ("add", 2, 3, 5),
    ("multiply", 2, 3, 6),
    ("add", 0, 0, 0),
    ("add", -2.5, 4.0, 1.5),
    ("multiply", -3, -4, 12),
)


class ToolDispatchTests(unittest.TestCase):
    """Verify allowlist dispatch, numeric/schema validation, and independent table."""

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

    def test_independent_expected_result_table(self) -> None:
        for tool, a, b, expected in INDEPENDENT_EXPECTED_TABLE:
            resp = example.dispatch_tool_call(
                {"tool": tool, "arguments": {"a": a, "b": b}}
            )
            self.assertTrue(resp["ok"], f"Expected success for {tool}({a}, {b})")
            self.assertEqual(
                resp["result"],
                expected,
                f"Mismatch for {tool}({a}, {b}): expected {expected}, got {resp['result']}",
            )

    def test_boundary_zero_negative_and_decimal(self) -> None:
        zero_resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 0, "b": 0}}
        )
        self.assertTrue(zero_resp["ok"])
        self.assertEqual(zero_resp["result"], 0)
        self.assertIs(type(zero_resp["result"]), int)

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

    def test_non_finite_floats_are_rejected(self) -> None:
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

    def test_missing_and_extra_arguments_are_rejected(self) -> None:
        missing = example.dispatch_tool_call({"tool": "add", "arguments": {"a": 2}})
        self._assert_error_envelope(missing, expected_code="VALIDATION_ERROR")

        extra = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}
        )
        self._assert_error_envelope(extra, expected_code="VALIDATION_ERROR")

    def test_invalid_request_structure_is_rejected(self) -> None:
        bad_req = example.dispatch_tool_call("not-a-mapping")  # type: ignore[arg-type]
        self._assert_error_envelope(bad_req, expected_code="INVALID_REQUEST")

        bad_args = example.dispatch_tool_call({"tool": "add", "arguments": [2, 3]})
        self._assert_error_envelope(bad_args, expected_code="VALIDATION_ERROR")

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
