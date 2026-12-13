"""Local MCP host launch-configuration validator and size comparison (R49-T009).

Validates ``command``, ``args``, and ``env`` without launching any process,
redacts all environment values, and compares three controlled configurations
(small, medium, large) using structural contract metrics.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Mapping

ENV_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

VALID_CONFIG: Dict[str, Any] = {
    "command": "python",
    "args": ["-m", "server", "--port", "8000"],
    "env": {
        "API_KEY": "local-secret-placeholder",
        "MODE": "development",
    },
}

EXPECTED_VALID_OUTPUT: Dict[str, Any] = {
    "ok": True,
    "command": "python",
    "args": ["-m", "server", "--port", "8000"],
    "environment_keys": ["API_KEY", "MODE"],
    "environment_values_redacted": True,
    "process_launched": False,
}

COMPARISON_FIXTURES: Dict[str, Dict[str, Any]] = {
    "small": {
        "command": "python",
        "args": ["-m", "server"],
        "env": {
            "MODE": "local-small-value",
        },
    },
    "medium": VALID_CONFIG,
    "large": {
        "command": "python",
        "args": [
            "-m",
            "server",
            "--port",
            "8000",
            "--host",
            "127.0.0.1",
            "--workers",
            "2",
        ],
        "env": {
            "API_KEY": "local-secret-placeholder",
            "MODE": "development",
            "LOG_LEVEL": "info-placeholder",
            "REGION": "local-region",
        },
    },
}


def _error_envelope(code: str, message: str) -> Dict[str, Any]:
    return {
        "ok": False,
        "process_launched": False,
        "error": {"code": code, "message": message},
    }


def validate_launch_config(config: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a host launch configuration and return a redacted summary."""
    if not isinstance(config, Mapping):
        return _error_envelope(
            "INVALID_CONFIG",
            f"Configuration must be a mapping, got {type(config).__name__}.",
        )

    command = config.get("command")
    if not isinstance(command, str) or not command.strip():
        return _error_envelope(
            "INVALID_COMMAND",
            "Field 'command' must be a non-empty string.",
        )

    if "args" not in config:
        return _error_envelope(
            "MISSING_ARGS",
            "Field 'args' is required and must be a list of strings.",
        )

    raw_args = config["args"]
    if not isinstance(raw_args, list):
        return _error_envelope(
            "INVALID_ARGS",
            f"Field 'args' must be a list of strings, got {type(raw_args).__name__}.",
        )

    validated_args: List[str] = []
    for idx, item in enumerate(raw_args):
        if not isinstance(item, str):
            return _error_envelope(
                "INVALID_ARGS",
                f"Argument at index {idx} must be a string, got {type(item).__name__}.",
            )
        validated_args.append(item)

    raw_env = config.get("env", {})
    if not isinstance(raw_env, Mapping):
        return _error_envelope(
            "INVALID_ENV",
            f"Field 'env' must be a mapping, got {type(raw_env).__name__}.",
        )

    env_keys: List[str] = []
    for key, value in raw_env.items():
        if not isinstance(key, str) or not ENV_KEY_PATTERN.match(key):
            return _error_envelope(
                "INVALID_ENV",
                "Environment variable names must be valid identifier strings.",
            )
        if not isinstance(value, str):
            return _error_envelope(
                "INVALID_ENV",
                f"Environment value for key '{key}' must be a string.",
            )
        env_keys.append(key)

    return {
        "ok": True,
        "command": command,
        "args": validated_args,
        "environment_keys": env_keys,
        "environment_values_redacted": True,
        "process_launched": False,
    }


def compare_controlled_configurations() -> List[Dict[str, Any]]:
    """Validate small, medium, and large fixtures and return structural metrics."""
    rows: List[Dict[str, Any]] = []
    for size_name in ("small", "medium", "large"):
        summary = validate_launch_config(COMPARISON_FIXTURES[size_name])
        rows.append(
            {
                "size": size_name,
                "ok": summary["ok"],
                "arg_count": len(summary["args"]),
                "env_key_count": len(summary["environment_keys"]),
                "environment_values_redacted": summary["environment_values_redacted"],
                "process_launched": summary["process_launched"],
            }
        )
    return rows


def main() -> int:
    payload = {
        "valid_summary": validate_launch_config(VALID_CONFIG),
        "comparison": compare_controlled_configurations(),
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
