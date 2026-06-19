"""Unit tests for the pipe-delimited EA wire protocol."""
from __future__ import annotations

import pytest

from app.models.enums import OrderSide
from app.services.execution.base import OpenOrderCommand
from app.services.execution.protocol import (
    PingMessage,
    RegisterMessage,
    ReplyMessage,
    encode_close,
    encode_open,
    parse_inbound,
)


def test_encode_open():
    cmd = OpenOrderCommand(
        symbol="GOLD", side=OrderSide.BUY, volume=0.01, deviation_points=20,
        comment="hz:abc",
    )
    assert encode_open("rid1", cmd) == "OPEN|rid1|GOLD|buy|0.01|20|hz:abc"


def test_encode_open_strips_delimiter_from_freetext():
    cmd = OpenOrderCommand(symbol="A|B", side=OrderSide.SELL, volume=1, comment="x|y")
    encoded = encode_open("r", cmd)
    # Exactly one leading "OPEN" + 6 separators = 7 fields, framing intact.
    assert encoded.count("|") == 6
    assert "A/B" in encoded and "x/y" in encoded


def test_encode_close():
    assert encode_close("rid2", 123456) == "CLOSE|rid2|123456"


def test_parse_register():
    msg = parse_inbound("REGISTER|broker-1|51234567|ICMarkets-Live01")
    assert isinstance(msg, RegisterMessage)
    assert (msg.broker_id, msg.login, msg.server) == (
        "broker-1", "51234567", "ICMarkets-Live01",
    )


def test_parse_ping():
    msg = parse_inbound("PING|broker-1")
    assert isinstance(msg, PingMessage)
    assert msg.broker_id == "broker-1"


def test_parse_reply_filled():
    msg = parse_inbound("REPLY|rid1|filled|123456|1950.25|")
    assert isinstance(msg, ReplyMessage)
    assert msg.request_id == "rid1"
    assert msg.result.ok is True
    assert msg.result.ticket == 123456
    assert msg.result.price == 1950.25
    assert msg.result.error is None


def test_parse_reply_rejected_carries_error():
    msg = parse_inbound("REPLY|rid1|rejected|0|0|not enough money")
    assert msg.result.ok is False
    assert msg.result.ticket is None
    assert msg.result.error == "not enough money"


def test_parse_reply_closed_is_success():
    msg = parse_inbound("REPLY|rid9|closed|123456|1951.00|")
    assert msg.result.ok is True
    assert msg.result.ticket == 123456


def test_parse_unknown_frame_raises():
    with pytest.raises(ValueError):
        parse_inbound("WAT|nonsense")
