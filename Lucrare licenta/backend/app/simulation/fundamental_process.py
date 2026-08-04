from __future__ import annotations

import numpy as np

from app.market.constants import MIN_PRICE


class FundamentalValueProcess:
    def __init__(
        self,
        initial_value: float = 100.0,
        mean_reversion: float = 0.01,
        volatility: float = 0.05,
        rng: np.random.Generator | None = None,
    ):
        self.value = initial_value
        self._long_run_mean = initial_value
        self.mean_reversion = mean_reversion
        self.volatility = volatility
        self.rng = rng or np.random.default_rng()

    def step(self) -> float:
        shock = self.rng.normal(0.0, self.volatility)
        self.value += self.mean_reversion * (self._long_run_mean - self.value) + shock
        self.value = max(MIN_PRICE, self.value)
        return self.value
