from __future__ import annotations

import numpy as np

from app.agents.base import GeneSpec


def bounds_arrays(genome_spec: list[GeneSpec]) -> tuple[np.ndarray, np.ndarray]:
    low = np.array([g.low for g in genome_spec], dtype=float)
    high = np.array([g.high for g in genome_spec], dtype=float)
    return low, high


def clamp_genome(genome: np.ndarray, genome_spec: list[GeneSpec]) -> np.ndarray:
    low, high = bounds_arrays(genome_spec)
    return np.clip(genome, low, high)
