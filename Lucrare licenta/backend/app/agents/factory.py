from __future__ import annotations

import numpy as np

from app.agents.base import Agent
from app.agents.broker_dealer import BrokerDealer
from app.agents.institutional_investor import InstitutionalInvestor
from app.agents.market_maker import MarketMaker
from app.agents.retail_investor import RetailInvestor

ARCHETYPES: dict[str, type[Agent]] = {
    RetailInvestor.archetype: RetailInvestor,
    InstitutionalInvestor.archetype: InstitutionalInvestor,
    BrokerDealer.archetype: BrokerDealer,
    MarketMaker.archetype: MarketMaker,
}


class AgentFactory:
    def __init__(self, rng: np.random.Generator | None = None):
        self.rng = rng or np.random.default_rng()
        self._next_serial: dict[str, int] = {}

    def _next_agent_id(self, archetype: str) -> str:
        serial = self._next_serial.get(archetype, 0)
        self._next_serial[archetype] = serial + 1
        return f"{archetype}_{serial}"

    def build_population(
        self, archetype: str, count: int, initial_cash: float, initial_inventory: float = 0.0
    ) -> list[Agent]:
        agent_cls = ARCHETYPES[archetype]
        return [
            agent_cls(
                self._next_agent_id(archetype),
                agent_cls.random_genome(self.rng),
                initial_cash,
                initial_inventory,
                rng=self.rng,
            )
            for _ in range(count)
        ]

    def build_all(
        self, counts: dict[str, int], initial_cash: dict[str, float], initial_inventory: float = 0.0
    ) -> dict[str, list[Agent]]:
        return {
            archetype: self.build_population(archetype, count, initial_cash[archetype], initial_inventory)
            for archetype, count in counts.items()
        }

    def build_from_genome(
        self, archetype: str, genome: np.ndarray, initial_cash: float, initial_inventory: float = 0.0
    ) -> Agent:
        agent_cls = ARCHETYPES[archetype]
        return agent_cls(self._next_agent_id(archetype), genome, initial_cash, initial_inventory, rng=self.rng)
