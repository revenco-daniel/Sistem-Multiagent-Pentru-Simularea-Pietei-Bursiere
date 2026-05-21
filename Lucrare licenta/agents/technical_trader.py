"""
Trader tehnic (chartist): foloseste incrucisarea mediilor mobile.
Cumpara la golden cross (MA_scurta > MA_lunga), vinde la death cross.
"""
from __future__ import annotations
import numpy as np
from agents.base_agent import BaseAgent


class TechnicalTrader(BaseAgent):
    """
    Strategie:
      - Calculeaza MA scurta si MA lunga la fiecare pas.
      - Golden cross (MA_s trece peste MA_l): semnal de cumparare.
      - Death cross  (MA_s trece sub MA_l):  semnal de vanzare.
      - Actioneaza numai la schimbarea semnalului (nu la fiecare pas).
    """

    def __init__(
        self,
        agent_id: int,
        model,
        initial_cash: float,
        initial_shares: int,
        short_window: int = 5,
        long_window: int = 20,
        position_fraction: float = 0.3,
    ):
        super().__init__(agent_id, model, initial_cash, initial_shares)
        self.short_window = short_window
        self.long_window = long_window
        self.position_fraction = position_fraction
        self._prev_signal: int = 0  # -1 vanzare, 0 neutru, 1 cumparare

    def _moving_average(self, window: int) -> float:
        prices = self.model.stock.price_history
        if len(prices) < window:
            return prices[-1]
        return float(np.mean(prices[-window:]))

    def step(self) -> None:
        self.record_wealth()

        prices = self.model.stock.price_history
        if len(prices) < self.long_window:
            return  # date insuficiente pentru MA lunga

        ma_short = self._moving_average(self.short_window)
        ma_long = self._moving_average(self.long_window)
        current_price = self.model.stock.current_price

        signal = 1 if ma_short > ma_long else -1

        if signal == 1 and self._prev_signal != 1:
            # Golden cross -> cumparare
            qty = int(self.cash * self.position_fraction / current_price)
            if qty > 0:
                bid = round(current_price * 1.002, 4)
                self.place_buy(bid, qty)

        elif signal == -1 and self._prev_signal != -1:
            # Death cross -> vanzare
            qty = int(self.shares * self.position_fraction)
            if qty > 0:
                ask = round(current_price * 0.998, 4)
                self.place_sell(ask, qty)

        self._prev_signal = signal
