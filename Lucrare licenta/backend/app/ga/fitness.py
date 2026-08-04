from __future__ import annotations

import numpy as np

from app.agents.base import Agent


def compute_fitness(agent: Agent, mark_price: float) -> float:
    if agent.initial_wealth <= 0:
        return 0.0
    return agent.wealth(mark_price) / agent.initial_wealth - 1.0


def summarize_fitness(fitnesses: list[float]) -> dict:
    arr = np.asarray(fitnesses, dtype=float)
    return {"mean": float(np.mean(arr)), "best": float(np.max(arr)), "worst": float(np.min(arr))}
