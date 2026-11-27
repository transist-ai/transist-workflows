#!/usr/bin/env python3
"""Validate the bounded, transport-independent managed verifier result."""

import json


MAX_RESULT_BYTES = 4096
MAX_DIAGNOSTIC_BYTES = 512
STATUSES = frozenset({"passed", "not_passed", "failed"})


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Reject ambiguous JSON objects rather than accepting their last value."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate verifier result field")
        result[key] = value
    return result


def parse_result(data: bytes) -> dict:
    """Return a validated verifier result or raise ValueError without exposing data.

    The verifier supplies UTF-8 JSON containing a status and an optional bounded
    one-line diagnostic. Callers must treat errors as failed verification.
    """
    if not isinstance(data, bytes) or len(data) > MAX_RESULT_BYTES:
        raise ValueError("invalid verifier result size")
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("invalid verifier result JSON") from error
    if not isinstance(result, dict) or not set(result) <= {"status", "diagnostic"}:
        raise ValueError("invalid verifier result fields")
    if not isinstance(result.get("status"), str) or result["status"] not in STATUSES:
        raise ValueError("invalid verifier result status")
    if "diagnostic" in result:
        message = result["diagnostic"]
        try:
            message_size = (
                len(message.encode("utf-8")) if isinstance(message, str) else 0
            )
        except UnicodeEncodeError as error:
            raise ValueError("invalid verifier diagnostic") from error
        if (
            not isinstance(message, str)
            or not message.strip()
            or message_size > MAX_DIAGNOSTIC_BYTES
            or any(
                ord(character) < 32 or ord(character) == 127 for character in message
            )
        ):
            raise ValueError("invalid verifier diagnostic")
    return result
