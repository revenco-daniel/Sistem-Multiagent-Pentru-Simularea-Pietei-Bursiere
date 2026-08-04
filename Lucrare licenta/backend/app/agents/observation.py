from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MarketSnapshot:
    tick: int
    day: int
    mid_price: float
    best_bid: float | None
    best_ask: float | None
    bid_depth: list[tuple[float, float]]
    ask_depth: list[tuple[float, float]]
    fundamental_value: float
    price_history: list[float]
    recent_trade_imbalance: float


@dataclass
class Observation:
    snapshot: MarketSnapshot
    own_cash: float
    own_inventory: float
    own_wealth: float
    confidence: float
