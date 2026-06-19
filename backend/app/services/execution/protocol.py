"""Pipe-delimited wire protocol between the backend and MQL5 EAs.

Chosen over JSON because MQL5 parses ``StringSplit(msg, '|')`` trivially with no
third-party JSON library. All frames are UTF-8 text.

Backend -> EA:
    OPEN|<request_id>|<symbol>|<side>|<volume>|<deviation>|<comment>
    CLOSE|<request_id>|<ticket>

EA -> Backend:
    REGISTER|<broker_id>|<login>|<server>
    PING|<broker_id>
    REPLY|<request_id>|<status>|<ticket>|<price>|<error>
        status ∈ {filled, rejected, error, closed}
"""
from __future__ import annotations

from dataclasses import dataclass

from app.services.execution.base import OpenOrderCommand, OrderResult

DELIM = "|"
SUCCESS_STATUSES = {"filled", "closed"}


def _clean(value: str) -> str:
    """Remove the delimiter from a free-text field so framing stays intact."""
    return value.replace(DELIM, "/")


def encode_open(request_id: str, command: OpenOrderCommand) -> str:
    return DELIM.join(
        [
            "OPEN",
            request_id,
            _clean(command.symbol),
            command.side.value,
            f"{command.volume:g}",
            str(command.deviation_points),
            _clean(command.comment),
        ]
    )


def encode_close(request_id: str, ticket: int) -> str:
    return DELIM.join(["CLOSE", request_id, str(ticket)])


@dataclass(frozen=True)
class RegisterMessage:
    broker_id: str
    login: str
    server: str


@dataclass(frozen=True)
class PingMessage:
    broker_id: str


@dataclass(frozen=True)
class ReplyMessage:
    request_id: str
    result: OrderResult


def _parse_optional_int(value: str) -> int | None:
    value = value.strip()
    if not value or value == "0":
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_optional_float(value: str) -> float | None:
    value = value.strip()
    if not value:
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if parsed != 0 else None


def parse_inbound(text: str) -> RegisterMessage | PingMessage | ReplyMessage:
    """Parse a message received from an EA. Raises ValueError on a bad frame."""
    parts = text.split(DELIM)
    kind = parts[0].upper()

    if kind == "REGISTER":
        if len(parts) < 4:
            raise ValueError(f"malformed REGISTER frame: {text!r}")
        return RegisterMessage(broker_id=parts[1], login=parts[2], server=parts[3])

    if kind == "PING":
        if len(parts) < 2:
            raise ValueError(f"malformed PING frame: {text!r}")
        return PingMessage(broker_id=parts[1])

    if kind == "REPLY":
        # REPLY|request_id|status|ticket|price|error
        if len(parts) < 3:
            raise ValueError(f"malformed REPLY frame: {text!r}")
        request_id = parts[1]
        status = parts[2].strip().lower()
        ticket = _parse_optional_int(parts[3]) if len(parts) > 3 else None
        price = _parse_optional_float(parts[4]) if len(parts) > 4 else None
        error = parts[5].strip() if len(parts) > 5 and parts[5].strip() else None
        result = OrderResult(
            ok=status in SUCCESS_STATUSES,
            ticket=ticket,
            price=price,
            error=error or (None if status in SUCCESS_STATUSES else status),
        )
        return ReplyMessage(request_id=request_id, result=result)

    raise ValueError(f"unknown frame type: {kind!r}")
