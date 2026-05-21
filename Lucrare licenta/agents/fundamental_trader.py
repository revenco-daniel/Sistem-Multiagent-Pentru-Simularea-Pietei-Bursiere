"""
Trader fundamental: cumpara actiunea subevaluata, vinde actiunea supraevaluata.
Estimeaza valoarea fundamentala cu o eroare gaussiana (zgomot informational).
"""
from __future__ import annotations
import numpy as np
from agents.base_agent import BaseAgent


class FundamentalTrader(BaseAgent):
    """
    Strategie:
      - Estimeaza valoarea fundamentala cu eroare relativa +/- noise_factor.
      - Daca pret_piata < estimare * (1 - threshold)  -> cumparare
      - Daca pret_piata > estimare * (1 + threshold)  -> vanzare
      - Marimea ordinului este proportionala cu gradul de evaluare gresita.
    """

    def __init__(
        self,
        agent_id: int,
        model,
        initial_cash: float,
        initial_shares: int,
        noise_factor: float = 0.04,
        threshold: float = 0.02,
        aggressiveness: float = 0.25,
    ):
        super().__init__(agent_id, model, initial_cash, initial_shares)
        self.noise_factor = noise_factor
        self.threshold = threshold
        self.aggressiveness = aggressiveness

    def _estimate_fundamental(self) -> float:
        true_val = self.model.stock.fundamental_value
        noise = np.random.normal(0.0, self.noise_factor * true_val)
        return max(0.01, true_val + noise)

    def step(self) -> None:
        self.record_wealth()

        price = self.model.stock.current_price
        estimated = self._estimate_fundamental()

        if price <= 0:
            return

        mispricing = (estimated - price) / price  # pozitiv = subevaluat, negativ = supraevaluat

        if mispricing > self.threshold:
            # Actiunea e subevaluata -> cumparare
            max_qty = int(self.cash * self.aggressiveness / price)
            # Cu cat subevaluarea e mai mare, cu atat cumpara mai mult
            qty = max(1, int(max_qty * min(mispricing * 4, 1.0)))
            bid = round(price * (1 + mispricing * 0.15), 4)
            self.place_buy(bid, qty)

        elif mispricing < -self.threshold:
            # Actiunea e supraevaluata -> vanzare
            max_qty = int(self.shares * self.aggressiveness)
            qty = max(1, int(max_qty * min(-mispricing * 4, 1.0)))
            ask = round(price * (1 + mispricing * 0.15), 4)
            self.place_sell(ask, qty)
