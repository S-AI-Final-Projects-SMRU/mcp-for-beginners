"""Local JSON tool dispatch fixture with a callable dependency interface (R49-T005).

Models external service isolation for 11-MCPServerHandsOnLabs: the dispatcher
validates tool names and numeric arguments first, then delegates execution to
an injectable callable interface backed by a deterministic local adapter.
"""

from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Mapping, Protocol, Tuple, Union

Number = Union[int, float]

ALLOWED_TOOLS: Tuple[str, str] = ("add", "multiply")
REQUIRED_ARG_NAMES: Tuple[str, str] = ("a", "b")

MOCK_LIMITATIONS: Tuple[str, ...] = (
    "Real network connectivity",
    "External API authentication",
    "Remote service availability",
    "Real service response formats",
    "Network timeout and retry behavior",
    "Production service reliability",
)


class OperationDependency(Protocol):
    """Callable interface for executing a validated tool operation."""

    def __call__(self, tool: str, a: Number, b: Number) -> Number:
        """Execute ``tool`` with validated numeric arguments ``a`` and ``b``."""


class DeterministicLocalAdapter:
    """Deterministic in-memory adapter implementing ``OperationDependency``."""

    def __init__(self) -> None:
        self.calls: List[Tuple[str, Number, Number]] = []

    def __call__(self, tool: str, a: Number, b: Number) -> Number:
        self.calls.append((tool, a, b))
        if tool == "add":
            return a + b
        if tool == "multiply":
            return a * b
        raise ValueError(f"Unsupported tool '{tool}'.")


def _error_envelope(
    *,
    tool: Any,
    arguments: Any,
    code: str,
    message: str,
) -> Dict[str, Any]:
    return {
        "ok": False,
        "is_error": True,
        "tool": tool,
        "arguments": arguments,
        "result": None,
        "error": {"code": code, "message": message},
    }


def _validate_number(name: str, value: Any) -> Number:
    if isinstance(value, bool):
        raise ValueError(
            f"Argument '{name}' must be a finite int or float, got bool ({value!r})."
        )
    if not isinstance(value, (int, float)):
        raise ValueError(
            f"Argument '{name}' must be a finite int or float, got {type(value).__name__}."
        )
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(
            f"Argument '{name}' must be a finite number, got {value!r}."
        )
    return value


def _validate_arguments(raw_arguments: Any) -> Dict[str, Number]:
    if not isinstance(raw_arguments, Mapping):
        raise ValueError(
            f"Arguments must be a JSON object mapping, got {type(raw_arguments).__name__}."
        )

    provided_keys = set(raw_arguments.keys())
    expected_keys = set(REQUIRED_ARG_NAMES)

    missing = sorted(expected_keys - provided_keys)
    if missing:
        raise ValueError(f"Missing required argument(s): {', '.join(missing)}.")

    extra = sorted(provided_keys - expected_keys)
    if extra:
        raise ValueError(f"Unexpected extra argument(s): {', '.join(extra)}.")

    return {
        "a": _validate_number("a", raw_arguments["a"]),
        "b": _validate_number("b", raw_arguments["b"]),
    }


def dispatch_tool_call(
    request: Mapping[str, Any],
    *,
    dependency: OperationDependency | None = None,
) -> Dict[str, Any]:
    """Validate a tool call and delegate execution to ``dependency``."""
    active_dependency: OperationDependency = (
        dependency if dependency is not None else DeterministicLocalAdapter()
    )

    if not isinstance(request, Mapping):
        return _error_envelope(
            tool=None,
            arguments=None,
            code="INVALID_REQUEST",
            message=f"Request must be a mapping, got {type(request).__name__}.",
        )

    tool_name = request.get("tool")
    raw_arguments = request.get("arguments")

    if not isinstance(tool_name, str) or not tool_name:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="INVALID_REQUEST",
            message="Request field 'tool' must be a non-empty string.",
        )

    if tool_name not in ALLOWED_TOOLS:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="UNKNOWN_TOOL",
            message=f"Unknown tool '{tool_name}'. Allowed tools: {', '.join(ALLOWED_TOOLS)}.",
        )

    try:
        validated_args = _validate_arguments(raw_arguments)
    except ValueError as exc:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=str(exc),
        )

    try:
        result = active_dependency(tool_name, validated_args["a"], validated_args["b"])
    except Exception as exc:
        return _error_envelope(
            tool=tool_name,
            arguments=validated_args,
            code="DEPENDENCY_ERROR",
            message=f"Dependency failed for '{tool_name}': {exc}",
        )

    return {
        "ok": True,
        "is_error": False,
        "tool": tool_name,
        "arguments": validated_args,
        "result": result,
        "error": None,
    }


def run_fixture() -> Dict[str, Any]:
    """Run deterministic valid, boundary, and error fixtures using the local adapter."""
    adapter = DeterministicLocalAdapter()
    return {
        "valid_calls": {
            "add": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": 2, "b": 3}},
                dependency=adapter,
            ),
            "multiply": dispatch_tool_call(
                {"tool": "multiply", "arguments": {"a": 2, "b": 3}},
                dependency=adapter,
            ),
        },
        "error_cases": {
            "unknown_tool": dispatch_tool_call(
                {"tool": "subtract", "arguments": {"a": 2, "b": 3}},
                dependency=adapter,
            ),
            "string_argument": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": "2", "b": 3}},
                dependency=adapter,
            ),
        },
        "adapter_calls": [list(call) for call in adapter.calls],
    }


def main() -> int:
    print(json.dumps(run_fixture(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
