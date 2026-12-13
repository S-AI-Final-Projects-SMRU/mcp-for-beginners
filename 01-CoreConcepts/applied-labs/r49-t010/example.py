"""Local capability negotiation and feature-gating simulation for R49-T010 (01-CoreConcepts).

Demonstrates set-intersection capability negotiation and pre-dispatch feature
gating using Python standard-library functionality only.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, Iterable, Set, Tuple

CLIENT_CAPABILITIES: Set[str] = {"tools", "resources"}
SERVER_CAPABILITIES: Set[str] = {"tools", "prompts"}

APPLIED_QUESTIONS: Tuple[Dict[str, str], ...] = (
    {
        "id": "Q1",
        "question": "Given client capabilities {'tools', 'resources'} and server capabilities {'tools', 'prompts'}, what negotiated capability set is produced?",
        "expected_answer": "{'tools'}",
        "rationale": "Negotiation uses set intersection. Only 'tools' is present in both sets.",
    },
    {
        "id": "Q2",
        "question": "Why is a 'resources' invocation rejected even though the client originally advertised support for resources?",
        "expected_answer": "Because 'resources' is not in the negotiated capability set; the server did not advertise it, so the invocation must be rejected before dispatch.",
        "rationale": "Client-side support alone does not establish that a capability is jointly available.",
    },
    {
        "id": "Q3",
        "question": "Where should the implementation reject an invocation of a capability that was not negotiated?",
        "expected_answer": "At the invocation boundary, immediately before dispatch.",
        "rationale": "Checking only during initial negotiation is insufficient if later invocation code does not enforce the negotiated set.",
    },
)


def _validate_capability_collection(name: str, raw: Any) -> Set[str]:
    if isinstance(raw, (str, bytes, dict)) or not isinstance(raw, (set, frozenset, list, tuple)):
        raise TypeError(
            f"{name} must be a set, frozenset, list, or tuple of capability strings, got {type(raw).__name__}."
        )
    validated: Set[str] = set()
    for item in raw:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{name} entries must be non-empty strings, got {item!r}.")
        validated.add(item)
    return validated


def negotiate_capabilities(
    client_capabilities: Iterable[str],
    server_capabilities: Iterable[str],
) -> Set[str]:
    """Return the set intersection of validated client and server capabilities."""
    client_set = _validate_capability_collection("client_capabilities", client_capabilities)
    server_set = _validate_capability_collection("server_capabilities", server_capabilities)
    return client_set & server_set


def default_dispatcher(capability: str) -> str:
    """Deterministic local dispatcher stub for negotiated capabilities."""
    if capability == "tools":
        return "tool executed"
    return f"{capability} executed"


def invoke_capability(
    capability: str,
    negotiated_capabilities: Iterable[str],
    dispatcher: Callable[[str], Any] = default_dispatcher,
) -> Dict[str, Any]:
    """Enforce negotiated capabilities at the invocation boundary before dispatch."""
    if not isinstance(capability, str) or not capability.strip():
        return {
            "ok": False,
            "capability": capability,
            "error": {
                "code": "INVALID_CAPABILITY",
                "message": "Capability name must be a non-empty string.",
            },
        }

    negotiated_set = _validate_capability_collection(
        "negotiated_capabilities",
        negotiated_capabilities,
    )
    if capability not in negotiated_set:
        return {
            "ok": False,
            "capability": capability,
            "error": {
                "code": "CAPABILITY_NOT_NEGOTIATED",
                "message": f"Capability '{capability}' was not negotiated.",
            },
        }

    result = dispatcher(capability)
    return {
        "ok": True,
        "capability": capability,
        "result": result,
    }


def run_fixture() -> Dict[str, Any]:
    """Run deterministic negotiation and invocation fixtures."""
    negotiated = negotiate_capabilities(CLIENT_CAPABILITIES, SERVER_CAPABILITIES)
    return {
        "client_capabilities": sorted(CLIENT_CAPABILITIES),
        "server_capabilities": sorted(SERVER_CAPABILITIES),
        "negotiated_capabilities": sorted(negotiated),
        "tools_invocation": invoke_capability("tools", negotiated),
        "resources_invocation": invoke_capability("resources", negotiated),
    }


def main() -> int:
    print(json.dumps(run_fixture(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
