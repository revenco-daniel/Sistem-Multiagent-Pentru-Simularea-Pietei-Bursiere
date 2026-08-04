from __future__ import annotations

import numpy as np

from app.agents.base import GeneSpec
from app.ga.genome import bounds_arrays


def gaussian_mutate(
    genome: np.ndarray,
    genome_spec: list[GeneSpec],
    rng: np.random.Generator,
    mutation_rate: float = 0.1,
    sigma_fraction: float = 0.1,
) -> np.ndarray:
    mutated = genome.copy()
    low, high = bounds_arrays(genome_spec)
    for i, spec in enumerate(genome_spec):
        if rng.random() < mutation_rate:
            sigma = (spec.high - spec.low) * sigma_fraction
            mutated[i] += rng.normal(0.0, sigma)
    return np.clip(mutated, low, high)
