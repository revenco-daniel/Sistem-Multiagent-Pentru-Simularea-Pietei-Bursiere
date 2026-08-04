from __future__ import annotations

from app.agents.base import Agent, GeneSpec, nudge_toward_bound, price_scale_factor
from app.agents.observation import Observation
from app.market.order import Order, OrderType, Side


class BrokerDealer(Agent):
    archetype = "broker_dealer"
    genome_spec = [
        GeneSpec("spread_markup", 0.05, 1.0),
        GeneSpec("inventory_limit", 10.0, 150.0),
        GeneSpec("internalization_rate", 0.1, 0.9),
        GeneSpec("hedge_aggressiveness", 0.1, 1.0),
    ]
    hedge_activation_threshold = 0.2
    internalization_urgency_multiplier = 5.0

    def __init__(self, agent_id: str, genome, initial_cash: float, initial_inventory: float = 0.0, rng=None):
        super().__init__(agent_id, genome, initial_cash, initial_inventory, rng)
        self.hedge_urgency = 0.5

    def decide(self, observation: Observation, tick: int) -> Order | None:
        snap = observation.snapshot
        if snap.mid_price <= 0:
            return None

        self._internalize_client_flow(snap.mid_price, snap.recent_trade_imbalance)

        limit = self.params["inventory_limit"]
        risk_fraction = abs(self.inventory) / limit if limit > 0 else 0.0
        if risk_fraction < self.hedge_activation_threshold:
            return None

        side = Side.SELL if self.inventory > 0 else Side.BUY
        scale = price_scale_factor(snap.fundamental_value)
        markup = self.params["spread_markup"] * (0.5 + self.hedge_urgency) * scale
        price = snap.mid_price - markup if side == Side.SELL else snap.mid_price + markup
        size = abs(self.inventory) * self.params["hedge_aggressiveness"] * risk_fraction
        return self.make_order(side, OrderType.LIMIT, size, tick, price=round(price, 2))

    def _internalize_client_flow(self, mid_price: float, recent_trade_imbalance: float) -> None:
        desired_change = -recent_trade_imbalance * self.params["internalization_rate"] * self.internalization_urgency_multiplier
        limit = self.params["inventory_limit"]
        clamped_inventory = max(-limit, min(limit, self.inventory + desired_change))
        actual_change = clamped_inventory - self.inventory
        self.cash -= mid_price * actual_change
        self.inventory = clamped_inventory

    def within_lifetime_update(self, pnl_delta: float, learning_rate: float = 0.1) -> None:
        super().within_lifetime_update(pnl_delta, learning_rate)
        sign = 1.0 if pnl_delta < 0 else (-1.0 if pnl_delta > 0 else 0.0)
        self.hedge_urgency = nudge_toward_bound(self.hedge_urgency, sign, learning_rate)

    def reset_for_new_generation(self, initial_cash: float, initial_inventory: float = 0.0) -> None:
        super().reset_for_new_generation(initial_cash, initial_inventory)
        self.hedge_urgency = 0.5
