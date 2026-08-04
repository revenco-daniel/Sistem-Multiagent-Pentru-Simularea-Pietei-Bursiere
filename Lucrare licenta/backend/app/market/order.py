from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from itertools import count

_order_id_counter = count(1)
_trade_id_counter = count(1)


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"


@dataclass
class Order:
    agent_id: str
    side: Side
    order_type: OrderType
    quantity: float
    price: float | None = None
    created_tick: int = 0
    order_id: int = field(default_factory=lambda: next(_order_id_counter))
    remaining_quantity: float = field(init=False)

    def __post_init__(self) -> None:
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("Limit orders require a price")
        self.remaining_quantity = self.quantity


@dataclass
class Trade:
    price: float
    quantity: float
    buy_order_id: int
    sell_order_id: int
    buy_agent_id: str
    sell_agent_id: str
    tick: int
    aggressor_side: Side
    trade_id: int = field(default_factory=lambda: next(_trade_id_counter))
