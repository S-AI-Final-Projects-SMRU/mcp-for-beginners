"""Local JSON tool dispatch fixture demonstrating failure isolation and recovery (R49-T008).

Models tool dispatch for 11-MCPServerHandsOnLabs/03-Setup without requiring
Docker, Azure, or PostgreSQL: a missing-argument request fails with a structured
error and zero tool execution, and the next independent valid request succeeds.
"""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, Mapping, Tuple, Union

Number = Union[int, float]
ToolHandler = Callable[[Number, Number], Number]

REQUIRED_ARG_NAMES: Tuple[str, str] = ("a", "b")

INVALID_MISSING_B_REQUEST: Dict[str, Any] = {
    "tool": "add",
    "arguments": {"a": 2},
}

RECOVERY_VALID_REQUEST: Dict[str, Any] = {
    "tool": "add",
    "arguments": {"a": 2, "b": 3},
}


def _tool_add(a: Number, b: Number) -> Number:
    return a + b


def _tool_multiply(a: Number, b: Number) -> Number:
    return a * b


ALLOWED_TOOLS: Dict[str, ToolHandler] = {
    "add": _tool_add,
    "multiply": _tool_multiply,
}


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
    registry: Mapping[str, ToolHandler] = ALLOWED_TOOLS,
) -> Dict[str, Any]:
    """Dispatch a local JSON tool call without mutating input or leaking state."""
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

    if tool_name not in registry:
        allowed = ", ".join(sorted(registry.keys()))
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="UNKNOWN_TOOL",
            message=f"Unknown tool '{tool_name}'. Allowed tools: {allowed}.",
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

    result = registry[tool_name](validated_args["a"], validated_args["b"])
    return {
        "ok": True,
        "is_error": False,
        "tool": tool_name,
        "arguments": validated_args,
        "result": result,
        "error": None,
    }


def run_failure_and_recovery_demo() -> Dict[str, Any]:
    """Run the documented missing-argument failure followed by valid recovery."""
    failed_response = dispatch_tool_call(INVALID_MISSING_B_REQUEST)
    recovered_response = dispatch_tool_call(RECOVERY_VALID_REQUEST)
    return {
        "failed_request": failed_response,
        "recovered_request": recovered_response,
    }


def main() -> int:
    print(json.dumps(run_failure_and_recovery_demo(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
