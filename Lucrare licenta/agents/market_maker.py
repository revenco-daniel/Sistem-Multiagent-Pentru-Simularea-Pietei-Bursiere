"""
Market maker: ofera lichiditate continua prin postarea de ordine bid si ask.
Ajusteaza spread-ul in functie de volatilitate si inventar.
"""
from __future__ import annotations
import numpy as np
from agents.base_agent import BaseAgent


class MarketMaker(BaseAgent):
    """
    Strategie:
      - La fiecare pas posteaza un bid (oferta de cumparare) si un ask (oferta de vanzare).
      - Half-spread = spread_baza + ajustare_volatilitate + ajustare_inventar.
      - Skew-ul inventarului: daca inventarul e prea mare, coboram midpoint-ul
        pentru a descuraja cumpararile si a incuraja vanzarile (si invers).
      - Profita din diferenta bid-ask (spread).
    """

    def __init__(
        self,
        agent_id: int,
        model,
        initial_cash: float,
        initial_shares: int,
        base_spread: float = 0.005,
        quote_size: int = 15,
        inventory_target: int = 150,
        inventory_risk: float = 0.0008,
        max_spread: float = 0.04,
    ):
        super().__init__(agent_id, model, initial_cash, initial_shares)
        self.base_spread = base_spread
        self.quote_size = quote_size
        self.inventory_target = inventory_target
        self.inventory_risk = inventory_risk
        self.max_spread = max_spread

    def _compute_half_spread(self) -> float:
        vol = self.model.stock.volatility(window=20)
        vol_adj = vol * 8.0
        inv_adj = abs(self.shares - self.inventory_target) * self.inventory_risk
        return min(self.base_spread + vol_adj + inv_adj, self.max_spread) / 2

    def _compute_skew(self) -> float:
        """Skew-ul ajusteaza midpointul in functie de inventar."""
        return (self.shares - self.inventory_target) * self.inventory_risk

    def step(self) -> None:
        self.record_wealth()

        price = self.model.stock.current_price
        if price <= 0:
            return

        half_spread = self._compute_half_spread()
        skew = self._compute_skew()

        bid_price = round(price * (1.0 - half_spread - skew), 4)
        ask_price = round(price * (1.0 + half_spread - skew), 4)

        # Asiguram ca ask > bid intotdeauna
        bid_price = max(0.01, bid_price)
        ask_price = max(bid_price + 0.01, ask_price)

        # Posteaza bid
        self.place_buy(bid_price, self.quote_size)

        # Posteaza ask
        self.place_sell(ask_price, self.quote_size)
