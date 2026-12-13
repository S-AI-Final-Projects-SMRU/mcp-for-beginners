"""Unit tests for the R49-T001 client-owned sampling consent state machine."""

from __future__ import annotations

import unittest

import example


class SamplingConsentMachineTests(unittest.TestCase):
    """Verify consent/request statuses, stub call counts, and boundary rejections."""

    def setUp(self) -> None:
        self.request = example.DEFAULT_FIXTURE_REQUEST
        self.stub = example.DeterministicModelStub()
        self.machine = example.SamplingConsentMachine(self.request, self.stub)

    def test_initial_statuses_are_pending_with_zero_stub_calls(self) -> None:
        self.assertEqual(self.machine.consent_status, example.CONSENT_PENDING)
        self.assertEqual(self.machine.request_status, example.REQUEST_PENDING)
        self.assertIsNone(self.machine.response)
        self.assertEqual(
            self.machine.history,
            [
                {
                    "consent_status": example.CONSENT_PENDING,
                    "request_status": example.REQUEST_PENDING,
                }
            ],
        )
        self.assertEqual(self.stub.call_count, 0)
        self.assertEqual(self.stub.calls, [])

    def test_approve_while_pending_sets_approved_and_completed_with_one_call(self) -> None:
        response = self.machine.approve()

        self.assertEqual(self.machine.consent_status, example.CONSENT_APPROVED)
        self.assertEqual(self.machine.request_status, example.REQUEST_COMPLETED)
        self.assertEqual(
            self.machine.history,
            [
                {
                    "consent_status": example.CONSENT_PENDING,
                    "request_status": example.REQUEST_PENDING,
                },
                {
                    "consent_status": example.CONSENT_APPROVED,
                    "request_status": example.REQUEST_COMPLETED,
                },
            ],
        )
        self.assertEqual(self.stub.call_count, 1)
        self.assertEqual(self.stub.calls, [self.request])
        self.assertEqual(response.role, "assistant")
        self.assertEqual(response.model, example.DEFAULT_CLIENT_MODEL)
        self.assertNotEqual(response.model, self.request.model_hint)
        self.assertEqual(response.stop_reason, "endTurn")
        self.assertIn("Monty Python", response.text)

    def test_deny_while_pending_sets_denied_without_execution_or_stub_call(self) -> None:
        summary = self.machine.deny(reason="User rejected request.")

        self.assertEqual(self.machine.consent_status, example.CONSENT_DENIED)
        self.assertEqual(self.machine.request_status, example.REQUEST_PENDING)
        self.assertIsNone(self.machine.response)
        self.assertEqual(
            self.machine.history,
            [
                {
                    "consent_status": example.CONSENT_PENDING,
                    "request_status": example.REQUEST_PENDING,
                },
                {
                    "consent_status": example.CONSENT_DENIED,
                    "request_status": example.REQUEST_PENDING,
                },
            ],
        )
        self.assertEqual(self.stub.call_count, 0)
        self.assertEqual(self.stub.calls, [])
        self.assertEqual(summary["consent_status"], example.CONSENT_DENIED)
        self.assertEqual(summary["request_status"], example.REQUEST_PENDING)
        self.assertEqual(summary["stub_call_count"], 0)

    def test_repeated_approval_is_rejected_without_extra_call(self) -> None:
        first_response = self.machine.approve()

        with self.assertRaises(example.InvalidConsentTransitionError):
            self.machine.approve()

        self.assertEqual(self.machine.consent_status, example.CONSENT_APPROVED)
        self.assertEqual(self.machine.request_status, example.REQUEST_COMPLETED)
        self.assertEqual(self.machine.response, first_response)
        self.assertEqual(self.stub.call_count, 1)
        self.assertEqual(self.stub.calls, [self.request])

    def test_conflicting_denial_after_approval_is_rejected_without_extra_call(self) -> None:
        first_response = self.machine.approve()

        with self.assertRaises(example.InvalidConsentTransitionError):
            self.machine.deny()

        self.assertEqual(self.machine.consent_status, example.CONSENT_APPROVED)
        self.assertEqual(self.machine.request_status, example.REQUEST_COMPLETED)
        self.assertEqual(self.machine.response, first_response)
        self.assertEqual(self.stub.call_count, 1)

    def test_repeated_denial_is_rejected_without_stub_call(self) -> None:
        self.machine.deny()

        with self.assertRaises(example.InvalidConsentTransitionError):
            self.machine.deny()

        self.assertEqual(self.machine.consent_status, example.CONSENT_DENIED)
        self.assertEqual(self.machine.request_status, example.REQUEST_PENDING)
        self.assertIsNone(self.machine.response)
        self.assertEqual(self.stub.call_count, 0)

    def test_conflicting_approval_after_denial_is_rejected_without_stub_call(self) -> None:
        self.machine.deny()

        with self.assertRaises(example.InvalidConsentTransitionError):
            self.machine.approve()

        self.assertEqual(self.machine.consent_status, example.CONSENT_DENIED)
        self.assertEqual(self.machine.request_status, example.REQUEST_PENDING)
        self.assertIsNone(self.machine.response)
        self.assertEqual(self.stub.call_count, 0)
        self.assertEqual(self.stub.calls, [])

    def test_demo_runner_is_deterministic(self) -> None:
        first_run = example.run_demo("both")
        second_run = example.run_demo("both")
        self.assertEqual(first_run, second_run)
        self.assertEqual(first_run["approve_flow"]["consent_status"], example.CONSENT_APPROVED)
        self.assertEqual(first_run["approve_flow"]["request_status"], example.REQUEST_COMPLETED)
        self.assertEqual(first_run["approve_flow"]["stub_call_count"], 1)
        self.assertEqual(first_run["deny_flow"]["consent_status"], example.CONSENT_DENIED)
        self.assertEqual(first_run["deny_flow"]["request_status"], example.REQUEST_PENDING)
        self.assertEqual(first_run["deny_flow"]["stub_call_count"], 0)


if __name__ == "__main__":
    unittest.main()
