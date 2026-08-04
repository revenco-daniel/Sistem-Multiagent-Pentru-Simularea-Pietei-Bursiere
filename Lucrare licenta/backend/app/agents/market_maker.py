from __future__ import annotations

import numpy as np

from app.agents.base import Agent, GeneSpec, price_scale_factor
from app.agents.observation import Observation
from app.market.constants import MIN_PRICE
from app.market.order import Order, OrderType, Side


class MarketMaker(Agent):
    archetype = "market_maker"
    genome_spec = [
        GeneSpec("base_spread", 0.05, 1.0),
        GeneSpec("inventory_skew_sensitivity", 0.0, 2.0),
        GeneSpec("quote_size", 1.0, 30.0),
        GeneSpec("volatility_spread_multiplier", 0.0, 5.0),
    ]
    max_short_inventory = 1_000_000.0

    def __init__(self, agent_id: str, genome, initial_cash: float, initial_inventory: float = 0.0, rng=None):
        super().__init__(agent_id, genome, initial_cash, initial_inventory, rng)
        self._quote_side_toggle = Side.BUY

    @staticmethod
    def _recent_volatility(price_history: list[float]) -> float:
        if len(price_history) < 3:
            return 0.0
        arr = np.asarray(price_history[-20:], dtype=float)
        returns = np.diff(arr) / arr[:-1]
        return float(np.std(returns)) if len(returns) > 1 else 0.0

    def decide(self, observation: Observation, tick: int) -> Order | None:
        snap = observation.snapshot
        if snap.mid_price <= 0:
            return None

        vol = self._recent_volatility(snap.price_history)
        scale = price_scale_factor(snap.fundamental_value)
        half_spread = (
            self.params["base_spread"] * scale + self.params["volatility_spread_multiplier"] * vol * snap.mid_price
        ) / 2.0
        inventory_skew_unit = 0.01
        skew = self.params["inventory_skew_sensitivity"] * observation.own_inventory * inventory_skew_unit * snap.mid_price
        fair_value = snap.mid_price - skew

        side = self._quote_side_toggle
        self._quote_side_toggle = Side.SELL if side == Side.BUY else Side.BUY

        price = fair_value - half_spread if side == Side.BUY else fair_value + half_spread
        if side == Side.BUY and snap.best_ask is not None:
            price = min(price, snap.best_ask - MIN_PRICE)
        elif side == Side.SELL and snap.best_bid is not None:
            price = max(price, snap.best_bid + MIN_PRICE)
        price = max(MIN_PRICE, price)
        size = self.params["quote_size"] * (0.5 + observation.confidence)
        return self.make_order(side, OrderType.LIMIT, size, tick, price=round(price, 2))
