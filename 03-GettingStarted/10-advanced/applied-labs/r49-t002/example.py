"""Local JSON tool dispatch fixture for R49-T002 (03-GettingStarted/10-advanced).

Demonstrates explicit allowlisted tool dispatch, strict schema/numeric
validation (rejecting booleans and non-numeric strings), and consistent
JSON-compatible success/error envelopes without MCP transport dependencies.
"""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, Mapping, Tuple, Union

Number = Union[int, float]
ToolHandler = Callable[[Number, Number], Number]

REQUIRED_ARG_NAMES: Tuple[str, str] = ("a", "b")


def _tool_add(a: Number, b: Number) -> Number:
    """Return the sum of two validated numeric arguments."""
    return a + b


def _tool_multiply(a: Number, b: Number) -> Number:
    """Return the product of two validated numeric arguments."""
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
    """Build a consistent JSON-compatible failure response."""
    return {
        "ok": False,
        "is_error": True,
        "tool": tool,
        "arguments": arguments,
        "result": None,
        "error": {
            "code": code,
            "message": message,
        },
    }


def _success_envelope(
    *,
    tool: str,
    arguments: Dict[str, Number],
    result: Number,
) -> Dict[str, Any]:
    """Build a consistent JSON-compatible success response."""
    return {
        "ok": True,
        "is_error": False,
        "tool": tool,
        "arguments": arguments,
        "result": result,
        "error": None,
    }


def _validate_number(name: str, value: Any) -> Number:
    """Validate that an argument is a finite int or float, rejecting bools and strings."""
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
    """Validate that arguments contain exactly 'a' and 'b' as finite numbers."""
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
    """Dispatch a local JSON tool call through an explicit allowlist and validator.

    Failed calls return a structured error envelope and never execute any tool.
    """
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

    handler = registry[tool_name]
    result = handler(validated_args["a"], validated_args["b"])
    return _success_envelope(
        tool=tool_name,
        arguments=validated_args,
        result=result,
    )


def run_fixture() -> Dict[str, Any]:
    """Execute deterministic valid, boundary, and error dispatch fixtures."""
    return {
        "valid_calls": {
            "add": dispatch_tool_call({"tool": "add", "arguments": {"a": 2, "b": 3}}),
            "multiply": dispatch_tool_call(
                {"tool": "multiply", "arguments": {"a": 2, "b": 3}}
            ),
        },
        "boundary_calls": {
            "smallest_int": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": 0, "b": 0}}
            ),
            "negative_and_decimal": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": -2.5, "b": 4.0}}
            ),
        },
        "error_cases": {
            "unknown_tool": dispatch_tool_call(
                {"tool": "subtract", "arguments": {"a": 2, "b": 3}}
            ),
            "string_argument": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": "2", "b": 3}}
            ),
            "boolean_argument": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": True, "b": 3}}
            ),
            "missing_argument": dispatch_tool_call(
                {"tool": "add", "arguments": {"a": 2}}
            ),
            "extra_argument": dispatch_tool_call(
                {"tool": "multiply", "arguments": {"a": 2, "b": 3, "c": 4}}
            ),
        },
    }


def main() -> int:
    print(json.dumps(run_fixture(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
