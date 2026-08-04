from __future__ import annotations

import numpy as np


def tournament_selection(
    genomes: list[np.ndarray], fitnesses: list[float], rng: np.random.Generator, tournament_size: int = 3
) -> np.ndarray:
    n = len(genomes)
    size = max(1, min(tournament_size, n))
    contenders = rng.integers(0, n, size=size)
    best_idx = max(contenders, key=lambda i: fitnesses[i])
    return genomes[best_idx].copy()
