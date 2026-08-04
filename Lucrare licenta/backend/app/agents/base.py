from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from app.agents.observation import MarketSnapshot, Observation
from app.market.order import Order, OrderType, Side


@dataclass(frozen=True)
class GeneSpec:
    name: str
    low: float
    high: float


def price_scale_factor(fundamental_value: float) -> float:
    return max(fundamental_value, 1.0) / 100.0


def nudge_toward_bound(value: float, sign: float, learning_rate: float) -> float:
    delta = learning_rate * sign * (1.0 - value if sign > 0 else value)
    return min(1.0, max(0.0, value + delta))


class Agent(ABC):
    genome_spec: list[GeneSpec] = []
    archetype: str = "agent"
    max_short_inventory: float = 0.0
    activity_fraction: float = 1.0

    def __init__(
        self,
        agent_id: str,
        genome: np.ndarray,
        initial_cash: float,
        initial_inventory: float = 0.0,
        rng: np.random.Generator | None = None,
    ):
        self.agent_id = agent_id
        self.cash = initial_cash
        self.inventory = initial_inventory
        self.initial_wealth = initial_cash
        self.confidence = 0.5
        self.rng = rng if rng is not None else np.random.default_rng()
        self._genome = np.asarray(genome, dtype=float)
        self.params: dict[str, float] = self._decode(self._genome)

    @property
    def genome(self) -> np.ndarray:
        return self._genome

    @genome.setter
    def genome(self, value: np.ndarray) -> None:
        self._genome = np.asarray(value, dtype=float)
        self.params = self._decode(self._genome)

    @classmethod
    def _decode(cls, genome: np.ndarray) -> dict[str, float]:
        return {spec.name: float(value) for spec, value in zip(cls.genome_spec, genome)}

    @classmethod
    def random_genome(cls, rng: np.random.Generator) -> np.ndarray:
        return np.array([rng.uniform(spec.low, spec.high) for spec in cls.genome_spec])

    def wealth(self, mark_price: float) -> float:
        return self.cash + self.inventory * mark_price

    def observe(self, snapshot: MarketSnapshot) -> Observation:
        return Observation(
            snapshot=snapshot,
            own_cash=self.cash,
            own_inventory=self.inventory,
            own_wealth=self.wealth(snapshot.mid_price),
            confidence=self.confidence,
        )

    @abstractmethod
    def decide(self, observation: Observation, tick: int) -> Order | None:
        pass

    def within_lifetime_update(self, pnl_delta: float, learning_rate: float = 0.1) -> None:
        sign = 1.0 if pnl_delta > 0 else (-1.0 if pnl_delta < 0 else 0.0)
        self.confidence = nudge_toward_bound(self.confidence, sign, learning_rate)

    def apply_trade(self, side: Side, price: float, quantity: float) -> None:
        if side == Side.BUY:
            self.cash -= price * quantity
            self.inventory += quantity
        else:
            self.cash += price * quantity
            self.inventory -= quantity

    def make_order(
        self,
        side: Side,
        order_type: OrderType,
        quantity: float,
        tick: int,
        price: float | None = None,
        clamp_price_hint: float | None = None,
    ) -> Order | None:
        reference_price = price if price is not None else clamp_price_hint
        quantity = self._clamp_quantity(side, quantity, reference_price)
        if quantity <= 1e-9:
            return None
        return Order(agent_id=self.agent_id, side=side, order_type=order_type, quantity=quantity, price=price, created_tick=tick)

    def _clamp_quantity(self, side: Side, quantity: float, price: float | None) -> float:
        quantity = max(0.0, quantity)
        if side == Side.SELL:
            sellable = self.inventory + self.max_short_inventory
            return min(quantity, max(0.0, sellable))
        if price and price > 0:
            affordable = self.cash / price
            return min(quantity, max(0.0, affordable))
        return quantity

    def reset_for_new_generation(self, initial_cash: float, initial_inventory: float = 0.0) -> None:
        self.cash = initial_cash
        self.inventory = initial_inventory
        self.initial_wealth = initial_cash
        self.confidence = 0.5
