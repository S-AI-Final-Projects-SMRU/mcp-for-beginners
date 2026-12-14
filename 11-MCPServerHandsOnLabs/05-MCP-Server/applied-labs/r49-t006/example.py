"""Local JSON tool dispatch fixture demonstrating refactoring equivalence (R49-T006).

Provides a straightforward ``baseline_dispatch`` alongside ``refactored_dispatch``
which extracts ``validate_tool_request`` as a single named responsibility while
preserving the exact JSON contract.
"""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, Mapping, Optional, Tuple, Union

Number = Union[int, float]
ToolHandler = Callable[[Number, Number], Number]

REQUIRED_ARG_NAMES: Tuple[str, str] = ("a", "b")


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


def _success_envelope(
    *,
    tool: str,
    arguments: Dict[str, Number],
    result: Number,
) -> Dict[str, Any]:
    return {
        "ok": True,
        "is_error": False,
        "tool": tool,
        "arguments": arguments,
        "result": result,
        "error": None,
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


def baseline_dispatch(
    request: Mapping[str, Any],
    *,
    registry: Mapping[str, ToolHandler] = ALLOWED_TOOLS,
) -> Dict[str, Any]:
    """Baseline single-function dispatcher with inline request and argument validation."""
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

    if not isinstance(raw_arguments, Mapping):
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=f"Arguments must be a JSON object mapping, got {type(raw_arguments).__name__}.",
        )

    provided_keys = set(raw_arguments.keys())
    expected_keys = set(REQUIRED_ARG_NAMES)
    missing = sorted(expected_keys - provided_keys)
    if missing:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=f"Missing required argument(s): {', '.join(missing)}.",
        )

    extra = sorted(provided_keys - expected_keys)
    if extra:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=f"Unexpected extra argument(s): {', '.join(extra)}.",
        )

    try:
        validated_args = {
            "a": _validate_number("a", raw_arguments["a"]),
            "b": _validate_number("b", raw_arguments["b"]),
        }
    except ValueError as exc:
        return _error_envelope(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=str(exc),
        )

    result = registry[tool_name](validated_args["a"], validated_args["b"])
    return _success_envelope(tool=tool_name, arguments=validated_args, result=result)


def validate_tool_request(
    request: Mapping[str, Any],
    *,
    allowed_tools: Mapping[str, ToolHandler] = ALLOWED_TOOLS,
) -> Tuple[bool, Optional[Tuple[str, Dict[str, Number]]], Optional[Dict[str, Any]]]:
    """Extracted responsibility: validate tool name allowlist and argument schema."""
    if not isinstance(request, Mapping):
        return (
            False,
            None,
            _error_envelope(
                tool=None,
                arguments=None,
                code="INVALID_REQUEST",
                message=f"Request must be a mapping, got {type(request).__name__}.",
            ),
        )

    tool_name = request.get("tool")
    raw_arguments = request.get("arguments")

    if not isinstance(tool_name, str) or not tool_name:
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="INVALID_REQUEST",
                message="Request field 'tool' must be a non-empty string.",
            ),
        )

    if tool_name not in allowed_tools:
        allowed = ", ".join(sorted(allowed_tools.keys()))
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="UNKNOWN_TOOL",
                message=f"Unknown tool '{tool_name}'. Allowed tools: {allowed}.",
            ),
        )

    if not isinstance(raw_arguments, Mapping):
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="VALIDATION_ERROR",
                message=f"Arguments must be a JSON object mapping, got {type(raw_arguments).__name__}.",
            ),
        )

    provided_keys = set(raw_arguments.keys())
    expected_keys = set(REQUIRED_ARG_NAMES)
    missing = sorted(expected_keys - provided_keys)
    if missing:
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="VALIDATION_ERROR",
                message=f"Missing required argument(s): {', '.join(missing)}.",
            ),
        )

    extra = sorted(provided_keys - expected_keys)
    if extra:
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="VALIDATION_ERROR",
                message=f"Unexpected extra argument(s): {', '.join(extra)}.",
            ),
        )

    try:
        validated_args = {
            "a": _validate_number("a", raw_arguments["a"]),
            "b": _validate_number("b", raw_arguments["b"]),
        }
    except ValueError as exc:
        return (
            False,
            None,
            _error_envelope(
                tool=tool_name,
                arguments=raw_arguments,
                code="VALIDATION_ERROR",
                message=str(exc),
            ),
        )

    return True, (tool_name, validated_args), None


def refactored_dispatch(
    request: Mapping[str, Any],
    *,
    registry: Mapping[str, ToolHandler] = ALLOWED_TOOLS,
) -> Dict[str, Any]:
    """Refactored dispatcher delegating validation to ``validate_tool_request``."""
    ok, validated, error_response = validate_tool_request(
        request,
        allowed_tools=registry,
    )
    if not ok or validated is None:
        assert error_response is not None
        return error_response

    tool_name, validated_args = validated
    result = registry[tool_name](validated_args["a"], validated_args["b"])
    return _success_envelope(tool=tool_name, arguments=validated_args, result=result)


def run_fixture() -> Dict[str, Any]:
    """Run deterministic valid and error fixtures through both dispatchers."""
    sample_requests = {
        "add": {"tool": "add", "arguments": {"a": 2, "b": 3}},
        "multiply": {"tool": "multiply", "arguments": {"a": 2, "b": 3}},
        "unknown_tool": {"tool": "subtract", "arguments": {"a": 2, "b": 3}},
        "string_argument": {"tool": "add", "arguments": {"a": "2", "b": 3}},
    }
    return {
        name: {
            "baseline": baseline_dispatch(req),
            "refactored": refactored_dispatch(req),
        }
        for name, req in sample_requests.items()
    }


def main() -> int:
    print(json.dumps(run_fixture(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
