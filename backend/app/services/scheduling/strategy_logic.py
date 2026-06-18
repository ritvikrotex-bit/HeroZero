"""Pure strategy-direction logic: which broker buys, which sells."""
from __future__ import annotations

from app.models.enums import OrderSide, StrategyDirection


def resolve_sides(
    direction: StrategyDirection,
) -> tuple[OrderSide | None, OrderSide | None]:
    """Map a strategy direction to (broker_a_side, broker_b_side).

    CUSTOM returns (None, None) — sides are decided by a later, explicit config.
    """
    if direction == StrategyDirection.BUY_A_SELL_B:
        return OrderSide.BUY, OrderSide.SELL
    if direction == StrategyDirection.SELL_A_BUY_B:
        return OrderSide.SELL, OrderSide.BUY
    return None, None
