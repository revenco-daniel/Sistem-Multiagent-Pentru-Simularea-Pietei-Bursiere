from __future__ import annotations

import numpy as np


def arithmetic_crossover(parent1: np.ndarray, parent2: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    alpha = rng.uniform(0.0, 1.0, size=parent1.shape)
    return alpha * parent1 + (1 - alpha) * parent2


def uniform_crossover(parent1: np.ndarray, parent2: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    mask = rng.random(parent1.shape) < 0.5
    return np.where(mask, parent1, parent2)
