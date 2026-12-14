"""Unit tests for the R49-T005 callable dependency interface and local adapter."""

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
    ("add", -2, 5, 3),
    ("multiply", -3, -4, 12),
)


class CallableDependencyTests(unittest.TestCase):
    """Verify allowlist, validation, callable injection, and error isolation."""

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

    def test_normal_add_and_multiply_with_local_adapter(self) -> None:
        adapter = example.DeterministicLocalAdapter()
        add_resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 2, "b": 3}},
            dependency=adapter,
        )
        mul_resp = example.dispatch_tool_call(
            {"tool": "multiply", "arguments": {"a": 2, "b": 3}},
            dependency=adapter,
        )
        self.assertTrue(add_resp["ok"])
        self.assertEqual(add_resp["result"], 5)
        self.assertTrue(mul_resp["ok"])
        self.assertEqual(mul_resp["result"], 6)
        self.assertEqual(adapter.calls, [("add", 2, 3), ("multiply", 2, 3)])

    def test_independent_expected_result_table(self) -> None:
        for tool, a, b, expected in INDEPENDENT_EXPECTED_TABLE:
            resp = example.dispatch_tool_call(
                {"tool": tool, "arguments": {"a": a, "b": b}}
            )
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], expected)

    def test_boundary_zero_negative_decimal_and_large_numbers(self) -> None:
        cases = [
            ({"tool": "add", "arguments": {"a": 0, "b": 0}}, 0),
            ({"tool": "add", "arguments": {"a": -2, "b": 5}}, 3),
            ({"tool": "add", "arguments": {"a": -2.5, "b": 4.0}}, 1.5),
            ({"tool": "multiply", "arguments": {"a": 10**12, "b": 3}}, 3 * 10**12),
        ]
        for req, expected in cases:
            resp = example.dispatch_tool_call(req)
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["result"], expected)

    def test_substitute_callable_can_be_injected_and_receives_validated_inputs(self) -> None:
        received: List[Tuple[str, example.Number, example.Number]] = []

        def custom_callable(tool: str, a: example.Number, b: example.Number) -> example.Number:
            received.append((tool, a, b))
            return 100 if tool == "add" else 200

        resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 2, "b": 3}},
            dependency=custom_callable,
        )
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["result"], 100)
        self.assertEqual(received, [("add", 2, 3)])

    def test_dependency_exception_becomes_structured_error(self) -> None:
        def failing_dependency(tool: str, a: example.Number, b: example.Number) -> example.Number:
            raise TimeoutError("simulated upstream timeout")

        resp = example.dispatch_tool_call(
            {"tool": "add", "arguments": {"a": 2, "b": 3}},
            dependency=failing_dependency,
        )
        self._assert_error_envelope(resp, expected_code="DEPENDENCY_ERROR")
        self.assertIn("simulated upstream timeout", resp["error"]["message"])

    def test_invalid_calls_never_invoke_dependency(self) -> None:
        adapter = example.DeterministicLocalAdapter()
        invalid_requests = [
            {"tool": "subtract", "arguments": {"a": 2, "b": 3}},
            {"tool": "add", "arguments": {"a": "2", "b": 3}},
            {"tool": "add", "arguments": {"a": True, "b": 3}},
            {"tool": "add", "arguments": {"a": 2}},
            {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}},
            {"tool": "add", "arguments": [2, 3]},
        ]
        expected_codes = [
            "UNKNOWN_TOOL",
            "VALIDATION_ERROR",
            "VALIDATION_ERROR",
            "VALIDATION_ERROR",
            "VALIDATION_ERROR",
            "VALIDATION_ERROR",
        ]
        for req, code in zip(invalid_requests, expected_codes):
            resp = example.dispatch_tool_call(req, dependency=adapter)
            self._assert_error_envelope(resp, expected_code=code)

        self.assertEqual(adapter.calls, [])


if __name__ == "__main__":
    unittest.main()
