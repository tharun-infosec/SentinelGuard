"""Controlled Docker operations for SentinelGuard response."""

import json
import subprocess

from response.policy import (
    NETWORK_NAME,
    TARGET_NAME,
    validate_target,
)


DOCKER_COMMAND = ["/usr/bin/sudo", "/usr/bin/docker"]
COMMAND_TIMEOUT = 30


class ResponseExecutionError(RuntimeError):
    """Raised when a Docker operation cannot be verified."""


def run_docker(arguments):
    """Execute Docker through the existing sudo boundary."""

    try:
        return subprocess.run(
            DOCKER_COMMAND + arguments,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            check=False,
        )

    except subprocess.TimeoutExpired as exc:
        raise ResponseExecutionError(
            "Docker command timed out; inspect actual state"
        ) from exc

    except OSError as exc:
        raise ResponseExecutionError(
            "Unable to execute Docker command"
        ) from exc


def inspect_object(arguments):
    """Retrieve and validate a Docker inspection object."""

    result = run_docker(arguments)

    if result.returncode != 0:
        raise ResponseExecutionError(
            result.stderr.strip() or "Docker inspection failed"
        )

    try:
        objects = json.loads(result.stdout)

        if (
            not isinstance(objects, list)
            or len(objects) != 1
            or not isinstance(objects[0], dict)
        ):
            raise ValueError("Unexpected inspection structure")

        return objects[0]

    except (ValueError, TypeError) as exc:
        raise ResponseExecutionError(
            "Invalid Docker inspection output"
        ) from exc


def inspect_client():
    """Inspect only the dedicated response client."""

    return inspect_object([
        "container", "inspect", TARGET_NAME
    ])


def inspect_network():
    """Inspect only the authorized laboratory network."""

    return inspect_object([
        "network", "inspect", NETWORK_NAME
    ])


def prepare_action(expected_id, action):
    """Validate current target and network configuration."""

    return validate_target(
        inspect_client(),
        inspect_network(),
        expected_id,
        action,
    )


def execute_action(target, approved=False):
    """Execute an explicitly approved and revalidated action."""

    if approved is not True:
        raise ResponseExecutionError(
            "Explicit operator approval required"
        )

    current = prepare_action(
        target["container_id"],
        target["action"],
    )

    if current != target:
        raise ResponseExecutionError(
            "Target or network changed after approval"
        )

    operation = (
        "disconnect"
        if current["action"] == "contain"
        else "connect"
    )

    result = run_docker([
        "network",
        operation,
        current["network_id"],
        current["container_id"],
    ])

    return result


def verify_outcome(target):
    """Verify the resulting network membership."""

    reverse_action = (
        "restore"
        if target["action"] == "contain"
        else "contain"
    )

    verified = prepare_action(
        target["container_id"],
        reverse_action,
    )

    if verified["network_id"] != target["network_id"]:
        raise ResponseExecutionError(
            "Network identity changed during response"
        )

    return True
