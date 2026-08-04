from __future__ import annotations

import numpy as np

from app.agents.base import Agent
from app.agents.factory import AgentFactory
from app.ga.crossover import arithmetic_crossover
from app.ga.mutation import gaussian_mutate
from app.ga.selection import tournament_selection


class Population:
    def __init__(
        self,
        archetype: str,
        agents: list[Agent],
        factory: AgentFactory,
        rng: np.random.Generator,
        tournament_size: int = 3,
        crossover_rate: float = 0.7,
        mutation_rate: float = 0.1,
        elite_count: int = 2,
    ):
        self.archetype = archetype
        self.agents = agents
        self.factory = factory
        self.rng = rng
        self.tournament_size = tournament_size
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elite_count = elite_count

    def evolve_generation(
        self, fitnesses: list[float], initial_cash: float, initial_inventory: float = 0.0
    ) -> list[Agent]:
        if len(fitnesses) != len(self.agents):
            raise ValueError("fitnesses must have one entry per current agent")

        agent_cls = type(self.agents[0])
        genomes = [a.genome for a in self.agents]

        order = list(np.argsort(fitnesses)[::-1])
        elite_count = min(self.elite_count, len(self.agents))
        new_genomes: list[np.ndarray] = [genomes[i].copy() for i in order[:elite_count]]

        while len(new_genomes) < len(self.agents):
            parent1 = tournament_selection(genomes, fitnesses, self.rng, self.tournament_size)
            parent2 = tournament_selection(genomes, fitnesses, self.rng, self.tournament_size)
            if self.rng.random() < self.crossover_rate:
                child = arithmetic_crossover(parent1, parent2, self.rng)
            else:
                child = parent1.copy()
            child = gaussian_mutate(child, agent_cls.genome_spec, self.rng, self.mutation_rate)
            new_genomes.append(child)

        new_agents = [
            self.factory.build_from_genome(self.archetype, genome, initial_cash, initial_inventory)
            for genome in new_genomes
        ]
        self.agents = new_agents
        return new_agents
