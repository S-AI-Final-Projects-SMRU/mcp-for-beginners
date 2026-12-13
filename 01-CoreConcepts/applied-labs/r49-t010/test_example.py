"""Unit tests for R49-T010 capability negotiation, gating, and applied questions."""

from __future__ import annotations

import unittest
from typing import List

import example


class CapabilityNegotiationTests(unittest.TestCase):
    """Verify set-intersection negotiation, pre-dispatch gating, and applied questions."""

    def test_exact_fixture_negotiation_produces_tools(self) -> None:
        negotiated = example.negotiate_capabilities(
            example.CLIENT_CAPABILITIES,
            example.SERVER_CAPABILITIES,
        )
        self.assertEqual(negotiated, {"tools"})

    def test_empty_and_multi_capability_intersections(self) -> None:
        self.assertEqual(example.negotiate_capabilities(set(), {"tools"}), set())
        self.assertEqual(example.negotiate_capabilities({"tools"}, set()), set())
        self.assertEqual(
            example.negotiate_capabilities(
                {"tools", "resources", "prompts"},
                {"resources", "prompts"},
            ),
            {"resources", "prompts"},
        )

    def test_malformed_capability_inputs_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            example.negotiate_capabilities("tools", {"tools"})  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            example.negotiate_capabilities({""}, {"tools"})

    def test_tools_invocation_succeeds_and_calls_dispatcher_once(self) -> None:
        calls: List[str] = []

        def spy_dispatcher(cap: str) -> str:
            calls.append(cap)
            return "tool executed"

        resp = example.invoke_capability("tools", {"tools"}, spy_dispatcher)
        self.assertEqual(resp, {"ok": True, "capability": "tools", "result": "tool executed"})
        self.assertEqual(calls, ["tools"])

    def test_resources_invocation_rejected_before_dispatch(self) -> None:
        calls: List[str] = []

        def spy_dispatcher(cap: str) -> str:
            calls.append(cap)
            return f"{cap} executed"

        resp = example.invoke_capability("resources", {"tools"}, spy_dispatcher)
        self.assertEqual(
            resp,
            {
                "ok": False,
                "capability": "resources",
                "error": {
                    "code": "CAPABILITY_NOT_NEGOTIATED",
                    "message": "Capability 'resources' was not negotiated.",
                },
            },
        )
        self.assertEqual(calls, [])

    def test_rejected_request_followed_by_valid_request_works_independently(self) -> None:
        calls: List[str] = []

        def spy_dispatcher(cap: str) -> str:
            calls.append(cap)
            return "tool executed"

        bad = example.invoke_capability("resources", {"tools"}, spy_dispatcher)
        self.assertFalse(bad["ok"])
        self.assertEqual(calls, [])

        good = example.invoke_capability("tools", {"tools"}, spy_dispatcher)
        self.assertTrue(good["ok"])
        self.assertEqual(good["result"], "tool executed")
        self.assertEqual(calls, ["tools"])

    def test_applied_question_1_predict_output(self) -> None:
        negotiated = example.negotiate_capabilities(
            {"tools", "resources"},
            {"tools", "prompts"},
        )
        self.assertEqual(negotiated, {"tools"})

    def test_applied_question_2_diagnose_failure(self) -> None:
        calls: List[str] = []
        negotiated = example.negotiate_capabilities(
            {"tools", "resources"},
            {"tools", "prompts"},
        )
        resp = example.invoke_capability(
            "resources",
            negotiated,
            lambda cap: (calls.append(cap), f"{cap} executed")[1],
        )
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["error"]["code"], "CAPABILITY_NOT_NEGOTIATED")
        self.assertEqual(calls, [])

    def test_applied_question_3_boundary_policy(self) -> None:
        calls: List[str] = []

        def spy_dispatcher(cap: str) -> str:
            calls.append(cap)
            return "tool executed"

        negotiated = {"tools"}
        unsupported = example.invoke_capability("resources", negotiated, spy_dispatcher)
        self.assertFalse(unsupported["ok"])
        self.assertEqual(len(calls), 0)

        supported = example.invoke_capability("tools", negotiated, spy_dispatcher)
        self.assertTrue(supported["ok"])
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
