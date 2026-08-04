from __future__ import annotations

from app.agents.base import Agent, GeneSpec, nudge_toward_bound, price_scale_factor
from app.agents.observation import MarketSnapshot, Observation
from app.market.order import Order, OrderType, Side


class InstitutionalInvestor(Agent):
    archetype = "institutional_investor"
    genome_spec = [
        GeneSpec("fundamental_weight", 0.0, 3.0),
        GeneSpec("position_limit", 50.0, 7000.0),
        GeneSpec("execution_slices", 2, 10),
        GeneSpec("rebalance_threshold", 0.01, 0.15),
        GeneSpec("risk_budget", 0.2, 1.0),
        GeneSpec("signal_smoothing_window", 1, 15),
    ]
    slice_edge_base = 0.1
    slice_edge_range = 0.4

    def __init__(self, agent_id: str, genome, initial_cash: float, initial_inventory: float = 0.0, rng=None):
        super().__init__(agent_id, genome, initial_cash, initial_inventory, rng)
        self.max_short_inventory = self.params["position_limit"]
        self.execution_aggressiveness = 0.5
        self._exec_side: Side | None = None
        self._exec_remaining_slices = 0
        self._exec_slice_qty = 0.0

    def _smoothed_reference_price(self, snapshot: MarketSnapshot) -> float:
        window = max(1, int(round(self.params["signal_smoothing_window"])))
        recent = snapshot.price_history[-window:]
        if not recent:
            return snapshot.mid_price
        return sum(recent) / len(recent)

    def _target_inventory(self, snapshot: MarketSnapshot) -> float:
        reference_price = self._smoothed_reference_price(snapshot)
        if reference_price <= 0:
            return 0.0
        mispricing = (snapshot.fundamental_value - reference_price) / reference_price
        limit = self.params["position_limit"]
        raw_target = mispricing * self.params["fundamental_weight"] * self.params["risk_budget"] * limit
        return max(-limit, min(limit, raw_target))

    def decide(self, observation: Observation, tick: int) -> Order | None:
        snap = observation.snapshot
        if self._exec_side is not None and self._exec_remaining_slices > 0:
            return self._emit_slice(snap, tick)

        if snap.mid_price <= 0:
            return None

        target = self._target_inventory(snap)
        gap = target - observation.own_inventory
        if abs(gap) < self.params["rebalance_threshold"] * self.params["position_limit"]:
            return None

        slices = max(1, int(round(self.params["execution_slices"])))
        self._exec_side = Side.BUY if gap > 0 else Side.SELL
        self._exec_remaining_slices = slices
        self._exec_slice_qty = abs(gap) / slices
        return self._emit_slice(snap, tick)

    def _emit_slice(self, snap: MarketSnapshot, tick: int) -> Order | None:
        self._exec_remaining_slices -= 1
        scale = price_scale_factor(snap.fundamental_value)
        edge = (self.slice_edge_base + self.slice_edge_range * self.execution_aggressiveness) * scale
        price = snap.mid_price + edge if self._exec_side == Side.BUY else snap.mid_price - edge
        order = self.make_order(self._exec_side, OrderType.LIMIT, self._exec_slice_qty, tick, price=round(price, 2))
        if self._exec_remaining_slices <= 0:
            self._exec_side = None
        return order

    def within_lifetime_update(self, pnl_delta: float, learning_rate: float = 0.1, slippage: float = 0.0) -> None:
        super().within_lifetime_update(pnl_delta, learning_rate)
        sign = -1.0 if slippage > 0 else (1.0 if slippage < 0 else 0.0)
        self.execution_aggressiveness = nudge_toward_bound(self.execution_aggressiveness, sign, learning_rate)

    def reset_for_new_generation(self, initial_cash: float, initial_inventory: float = 0.0) -> None:
        super().reset_for_new_generation(initial_cash, initial_inventory)
        self.execution_aggressiveness = 0.5
        self._exec_side = None
        self._exec_remaining_slices = 0
