"""Minimal local state machine demonstrating client-owned consent for MCP sampling.

Connects the lesson's ``sampling/createMessage`` concepts (server request,
client-owned consent gate, client-chosen model execution, and ``CreateMessageResult``
shape) to a deterministic, offline-only Python state machine.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from typing import Dict, List, Optional

CONSENT_PENDING = "pending"
CONSENT_APPROVED = "approved"
CONSENT_DENIED = "denied"

REQUEST_PENDING = "pending"
REQUEST_COMPLETED = "completed"

DEFAULT_CLIENT_MODEL = "local-stub-model"

FIXTURE_SUMMARIES: Dict[str, str] = {
    "req-blog-summary-001": (
        "Deterministic stub abstract: Python was named after Monty Python's "
        "Flying Circus rather than the snake."
    ),
    "req-product-desc-002": (
        "Deterministic stub description: Crisp red paprika, juicy and fresh "
        "for everyday cooking."
    ),
}


class InvalidConsentTransitionError(RuntimeError):
    """Raised when a consent decision is attempted after leaving ``pending``."""


@dataclass(frozen=True)
class SamplingRequest:
    """Subset of an MCP ``sampling/createMessage`` request owned by the server."""

    request_id: str
    server_name: str
    prompt: str
    system_prompt: str = "You are a helpful assistant."
    model_hint: str = "gpt-5.1"
    max_tokens: int = 100


@dataclass(frozen=True)
class SamplingResponse:
    """Subset of an MCP sampling response returned by the client."""

    role: str
    text: str
    model: str
    stop_reason: str = "endTurn"


class DeterministicModelStub:
    """In-memory model stub that records every invocation without network or GPU."""

    def __init__(self, selected_model: str = DEFAULT_CLIENT_MODEL) -> None:
        self.selected_model = selected_model
        self.call_count: int = 0
        self.calls: List[SamplingRequest] = []

    def generate(self, request: SamplingRequest) -> SamplingResponse:
        """Return a deterministic fixture response and record the stub call."""
        self.call_count += 1
        self.calls.append(request)
        text = FIXTURE_SUMMARIES.get(
            request.request_id,
            f"Deterministic stub output for {request.request_id}: {request.prompt[:48]}",
        )
        return SamplingResponse(
            role="assistant",
            text=text,
            model=self.selected_model,
            stop_reason="endTurn",
        )


class SamplingConsentMachine:
    """Client-side state machine enforcing single-use consent for sampling."""

    def __init__(
        self,
        request: SamplingRequest,
        model_stub: DeterministicModelStub,
    ) -> None:
        self.request = request
        self.model_stub = model_stub
        self.consent_status: str = CONSENT_PENDING
        self.request_status: str = REQUEST_PENDING
        self.response: Optional[SamplingResponse] = None
        self.denial_reason: Optional[str] = None
        self.history: List[Dict[str, str]] = [
            {
                "consent_status": CONSENT_PENDING,
                "request_status": REQUEST_PENDING,
            }
        ]

    def approve(self) -> SamplingResponse:
        """Approve a pending request, call the model stub once, and complete execution."""
        if self.consent_status != CONSENT_PENDING:
            raise InvalidConsentTransitionError(
                f"Cannot approve request '{self.request.request_id}' when "
                f"consent_status is '{self.consent_status}' and "
                f"request_status is '{self.request_status}'."
            )

        response = self.model_stub.generate(self.request)
        self.consent_status = CONSENT_APPROVED
        self.request_status = REQUEST_COMPLETED
        self.response = response
        self.history.append(
            {
                "consent_status": CONSENT_APPROVED,
                "request_status": REQUEST_COMPLETED,
            }
        )
        return response

    def deny(self, reason: str = "Client denied delegated sampling.") -> Dict[str, object]:
        """Deny a pending request without invoking the model stub or executing the request."""
        if self.consent_status != CONSENT_PENDING:
            raise InvalidConsentTransitionError(
                f"Cannot deny request '{self.request.request_id}' when "
                f"consent_status is '{self.consent_status}' and "
                f"request_status is '{self.request_status}'."
            )

        self.consent_status = CONSENT_DENIED
        self.denial_reason = reason
        self.history.append(
            {
                "consent_status": CONSENT_DENIED,
                "request_status": self.request_status,
            }
        )
        return self.summary()

    def summary(self) -> Dict[str, object]:
        """Return a JSON-serializable snapshot of consent and request status."""
        return {
            "request_id": self.request.request_id,
            "server_name": self.request.server_name,
            "model_hint": self.request.model_hint,
            "consent_status": self.consent_status,
            "request_status": self.request_status,
            "stub_call_count": self.model_stub.call_count,
            "history": [dict(entry) for entry in self.history],
            "response": asdict(self.response) if self.response is not None else None,
            "denial_reason": self.denial_reason,
        }


DEFAULT_FIXTURE_REQUEST = SamplingRequest(
    request_id="req-blog-summary-001",
    server_name="blog-server",
    prompt=(
        "Create an abstract of the following blog post: "
        "title: Where Python comes from and draft: "
        "Python is actually named after Monty Python Flying Circus"
    ),
    system_prompt="You are a helpful assistant.",
    model_hint="gpt-5.1",
    max_tokens=100,
)


def run_demo(scenario: str = "both") -> Dict[str, object]:
    """Run deterministic approval and/or denial fixtures locally."""
    results: Dict[str, object] = {}

    if scenario in ("approve", "both"):
        approve_stub = DeterministicModelStub()
        approve_machine = SamplingConsentMachine(DEFAULT_FIXTURE_REQUEST, approve_stub)
        initial_consent_status = approve_machine.consent_status
        initial_request_status = approve_machine.request_status
        approve_machine.approve()
        results["approve_flow"] = {
            "initial_consent_status": initial_consent_status,
            "initial_request_status": initial_request_status,
            **approve_machine.summary(),
        }

    if scenario in ("deny", "both"):
        deny_stub = DeterministicModelStub()
        deny_machine = SamplingConsentMachine(DEFAULT_FIXTURE_REQUEST, deny_stub)
        initial_consent_status = deny_machine.consent_status
        initial_request_status = deny_machine.request_status
        deny_machine.deny(reason="User declined sampling request in client prompt.")
        results["deny_flow"] = {
            "initial_consent_status": initial_consent_status,
            "initial_request_status": initial_request_status,
            **deny_machine.summary(),
        }

    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run deterministic MCP client sampling consent state machine fixture."
    )
    parser.add_argument(
        "--scenario",
        choices=("approve", "deny", "both"),
        default="both",
        help="Fixture scenario to execute (default: both).",
    )
    args = parser.parse_args()
    print(json.dumps(run_demo(args.scenario), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
