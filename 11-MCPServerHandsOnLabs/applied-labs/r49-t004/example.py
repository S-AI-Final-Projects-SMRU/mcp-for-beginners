"""Local JSON tool dispatch fixture with intermediate-state tracing (R49-T004).

Models tool dispatch for 11-MCPServerHandsOnLabs without requiring PostgreSQL
or an MCP transport: records deterministic intermediate states at each stage
and enforces an invariant linking recorded states to the final output.
"""

from __future__ import annotations

import json
import math
from typing import Any, Callable, Dict, List, Mapping, Tuple, Union

Number = Union[int, float]
ToolHandler = Callable[[Number, Number], Number]

REQUIRED_ARG_NAMES: Tuple[str, str] = ("a", "b")


class InvariantViolationError(AssertionError):
    """Raised when the recorded intermediate state contradicts the final output."""


def _tool_add(a: Number, b: Number) -> Number:
    return a + b


def _tool_multiply(a: Number, b: Number) -> Number:
    return a * b


ALLOWED_TOOLS: Dict[str, ToolHandler] = {
    "add": _tool_add,
    "multiply": _tool_multiply,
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


def _fail_response(
    *,
    tool: Any,
    arguments: Any,
    code: str,
    message: str,
    trace: List[Dict[str, Any]],
) -> Dict[str, Any]:
    trace.append(
        {
            "stage": "result_produced",
            "status": "failed",
            "error_code": code,
            "final_result": None,
        }
    )
    return {
        "ok": False,
        "is_error": True,
        "tool": tool,
        "arguments": arguments,
        "result": None,
        "error": {"code": code, "message": message},
        "intermediate_states": trace,
    }


def dispatch_with_trace(
    request: Mapping[str, Any],
    *,
    registry: Mapping[str, ToolHandler] = ALLOWED_TOOLS,
) -> Dict[str, Any]:
    """Dispatch a local JSON tool call and record each intermediate stage."""
    trace: List[Dict[str, Any]] = []

    if not isinstance(request, Mapping):
        trace.append(
            {
                "stage": "request_received",
                "status": "failed",
                "reason": f"Request must be a mapping, got {type(request).__name__}.",
            }
        )
        return _fail_response(
            tool=None,
            arguments=None,
            code="INVALID_REQUEST",
            message=f"Request must be a mapping, got {type(request).__name__}.",
            trace=trace,
        )

    tool_name = request.get("tool")
    raw_arguments = request.get("arguments")
    trace.append(
        {
            "stage": "request_received",
            "status": "ok",
            "tool": tool_name,
            "raw_arguments": raw_arguments,
        }
    )

    if not isinstance(tool_name, str) or not tool_name:
        trace.append(
            {
                "stage": "tool_allowlist_checked",
                "status": "failed",
                "validated_tool": None,
                "allowed": False,
            }
        )
        return _fail_response(
            tool=tool_name,
            arguments=raw_arguments,
            code="INVALID_REQUEST",
            message="Request field 'tool' must be a non-empty string.",
            trace=trace,
        )

    if tool_name not in registry:
        trace.append(
            {
                "stage": "tool_allowlist_checked",
                "status": "failed",
                "validated_tool": tool_name,
                "allowed": False,
            }
        )
        allowed = ", ".join(sorted(registry.keys()))
        return _fail_response(
            tool=tool_name,
            arguments=raw_arguments,
            code="UNKNOWN_TOOL",
            message=f"Unknown tool '{tool_name}'. Allowed tools: {allowed}.",
            trace=trace,
        )

    trace.append(
        {
            "stage": "tool_allowlist_checked",
            "status": "ok",
            "validated_tool": tool_name,
            "allowed": True,
        }
    )

    try:
        validated_args = _validate_arguments(raw_arguments)
    except ValueError as exc:
        trace.append(
            {
                "stage": "arguments_validated",
                "status": "failed",
                "error": str(exc),
            }
        )
        return _fail_response(
            tool=tool_name,
            arguments=raw_arguments,
            code="VALIDATION_ERROR",
            message=str(exc),
            trace=trace,
        )

    trace.append(
        {
            "stage": "arguments_validated",
            "status": "ok",
            "validated_arguments": dict(validated_args),
        }
    )

    computed_result = registry[tool_name](validated_args["a"], validated_args["b"])
    trace.append(
        {
            "stage": "calculation_performed",
            "status": "ok",
            "tool": tool_name,
            "validated_arguments": dict(validated_args),
            "computed_result": computed_result,
        }
    )

    trace.append(
        {
            "stage": "result_produced",
            "status": "ok",
            "final_result": computed_result,
        }
    )

    return {
        "ok": True,
        "is_error": False,
        "tool": tool_name,
        "arguments": validated_args,
        "result": computed_result,
        "error": None,
        "intermediate_states": trace,
    }


def verify_trace_invariant(response: Mapping[str, Any]) -> None:
    """Verify the invariant linking intermediate_states to the final output."""
    trace = response.get("intermediate_states")
    if not isinstance(trace, list) or not trace:
        raise InvariantViolationError("Missing or empty intermediate_states trace.")

    stages = {entry.get("stage"): entry for entry in trace if isinstance(entry, Mapping)}

    if response.get("ok") is True:
        if response.get("is_error") is not False or response.get("error") is not None:
            raise InvariantViolationError("Success response must have is_error=False and error=None.")

        required_stages = (
            "request_received",
            "tool_allowlist_checked",
            "arguments_validated",
            "calculation_performed",
            "result_produced",
        )
        for stage_name in required_stages:
            entry = stages.get(stage_name)
            if entry is None or entry.get("status") != "ok":
                raise InvariantViolationError(
                    f"Success trace missing ok stage '{stage_name}'."
                )

        allow_entry = stages["tool_allowlist_checked"]
        args_entry = stages["arguments_validated"]
        calc_entry = stages["calculation_performed"]
        prod_entry = stages["result_produced"]

        tool = allow_entry.get("validated_tool")
        args = args_entry.get("validated_arguments")
        computed = calc_entry.get("computed_result")
        final_result = response.get("result")

        if tool not in ALLOWED_TOOLS or tool != response.get("tool"):
            raise InvariantViolationError(
                f"Validated tool {tool!r} does not match response tool {response.get('tool')!r}."
            )
        if args != response.get("arguments"):
            raise InvariantViolationError(
                f"Validated arguments {args!r} do not match response arguments {response.get('arguments')!r}."
            )
        if computed != final_result or prod_entry.get("final_result") != final_result:
            raise InvariantViolationError(
                f"Computed state {computed!r} / produced {prod_entry.get('final_result')!r} "
                f"does not match final result {final_result!r}."
            )

        expected_op = args["a"] + args["b"] if tool == "add" else args["a"] * args["b"]
        if final_result != expected_op:
            raise InvariantViolationError(
                f"Final result {final_result!r} disagrees with {tool}({args['a']}, {args['b']}) == {expected_op!r}."
            )
    else:
        if response.get("is_error") is not True or response.get("result") is not None:
            raise InvariantViolationError("Failure response must have is_error=True and result=None.")
        if "calculation_performed" in stages:
            raise InvariantViolationError(
                "Failure trace must not contain 'calculation_performed'."
            )
        prod_entry = stages.get("result_produced")
        if prod_entry is None or prod_entry.get("status") != "failed":
            raise InvariantViolationError("Failure trace must end with failed result_produced.")


def run_fixture() -> Dict[str, Any]:
    """Execute deterministic valid, boundary, and error traced fixtures."""
    return {
        "valid_calls": {
            "add": dispatch_with_trace({"tool": "add", "arguments": {"a": 2, "b": 3}}),
            "multiply": dispatch_with_trace(
                {"tool": "multiply", "arguments": {"a": 2, "b": 3}}
            ),
        },
        "boundary_calls": {
            "zero": dispatch_with_trace({"tool": "add", "arguments": {"a": 0, "b": 0}}),
            "negative_and_decimal": dispatch_with_trace(
                {"tool": "add", "arguments": {"a": -2.5, "b": 4.0}}
            ),
        },
        "error_cases": {
            "unknown_tool": dispatch_with_trace(
                {"tool": "subtract", "arguments": {"a": 2, "b": 3}}
            ),
            "string_argument": dispatch_with_trace(
                {"tool": "add", "arguments": {"a": "2", "b": 3}}
            ),
        },
    }


def main() -> int:
    print(json.dumps(run_fixture(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
