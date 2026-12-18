"""Orchestrate approved and audited response operations."""

from response.audit import (
    record_request,
    complete_request,
    get_response_history,
)

from response.executor import (
    prepare_action,
    execute_action,
    verify_outcome,
)


class ResponseServiceError(RuntimeError):
    """Raised when a response request cannot proceed."""


def process_response(
    conn,
    target,
    operator,
    reason,
    approved=False,
    alert_id=None,
):
    """Execute an approved response with persistent auditing."""

    if approved is not True:
        raise ResponseServiceError(
            "Explicit operator approval required"
        )

    for entry in get_response_history(conn):
        if entry["status"] in {"pending", "uncertain"}:
            raise ResponseServiceError(
                "Unresolved response record requires review"
            )

    current = prepare_action(
        target["container_id"],
        target["action"],
    )

    if current != target:
        raise ResponseServiceError(
            "Target changed after preparation"
        )

    request_id = record_request(
        conn,
        current,
        operator,
        reason,
        approved=True,
        alert_id=alert_id,
    )

    command_result = None
    execution_error = None

    try:
        command_result = execute_action(
            current,
            approved=True,
        )

    except Exception as exc:
        execution_error = str(exc)

    try:
        verified = verify_outcome(current)

        if verified is not True:
            raise ResponseServiceError(
                "Unexpected verification result"
            )

    except Exception as exc:
        status = "uncertain"
        result = (
            f"Requested state could not be verified: {exc}"
        )

        if execution_error:
            result += f"; Execution error: {execution_error}"

        elif command_result is not None:
            result += (
                f"; Docker exit code: "
                f"{command_result.returncode}"
            )

    else:
        if (
            execution_error is None
            and command_result is not None
            and command_result.returncode == 0
        ):
            status = "succeeded"
            result = (
                "Docker command succeeded and requested "
                "network membership was verified"
            )

        else:
            status = "uncertain"
            result = (
                "Requested network state observed, "
                "but command execution was not confirmed"
            )

            if execution_error:
                result += f"; Execution error: {execution_error}"

            elif command_result is not None:
                result += (
                    f"; Docker exit code: "
                    f"{command_result.returncode}"
                )

    complete_request(
        conn,
        request_id,
        status,
        result[:4000],
    )

    return {
        "request_id": request_id,
        "action": current["action"],
        "container_id": current["container_id"],
        "status": status,
        "result": result[:4000],
    }
