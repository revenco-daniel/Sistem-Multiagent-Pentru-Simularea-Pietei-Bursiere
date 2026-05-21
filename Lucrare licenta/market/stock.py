"""
Actiunea simulata cu valoare fundamentala si istoric de preturi.
Valoarea fundamentala urmeaza un mers aleator log-normal cu drift mic.
"""
from __future__ import annotations
import numpy as np
from typing import List, Optional


class Stock:
    def __init__(
        self,
        symbol: str = "SIM",
        initial_price: float = 100.0,
        fundamental_volatility: float = 0.008,
        drift: float = 0.0002,
    ):
        self.symbol = symbol
        self.fundamental_value: float = initial_price
        self._fundamental_vol = fundamental_volatility
        self._drift = drift

        self.price_history: List[float] = [initial_price]
        self.fundamental_history: List[float] = [initial_price]
        self.volume_history: List[int] = [0]

    # ------------------------------------------------------------------
    # Actualizari
    # ------------------------------------------------------------------

    def update_fundamental(self) -> None:
        """Pasul mersului aleator al valorii fundamentale."""
        shock = np.random.normal(self._drift, self._fundamental_vol)
        self.fundamental_value = max(0.01, self.fundamental_value * np.exp(shock))
        self.fundamental_history.append(round(self.fundamental_value, 4))

    def update_market_price(self, price: float, volume: int = 0) -> None:
        self.price_history.append(round(price, 4))
        self.volume_history.append(volume)

    # ------------------------------------------------------------------
    # Proprietati si statistici
    # ------------------------------------------------------------------

    @property
    def current_price(self) -> float:
        return self.price_history[-1]

    def returns(self, window: Optional[int] = None) -> List[float]:
        prices = self.price_history if window is None else self.price_history[-window - 1:]
        if len(prices) < 2:
            return [0.0]
        return [(prices[i] - prices[i - 1]) / prices[i - 1] for i in range(1, len(prices))]

    def volatility(self, window: int = 20) -> float:
        rets = self.returns(window)
        return float(np.std(rets)) if len(rets) > 1 else 0.0

    def moving_average(self, window: int) -> float:
        hist = self.price_history[-window:]
        return float(np.mean(hist)) if hist else self.current_price
