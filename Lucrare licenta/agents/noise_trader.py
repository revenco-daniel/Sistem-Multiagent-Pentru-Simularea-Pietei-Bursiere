"""
Noise trader: tranzactioneaza aleator, adaugand zgomot si volatilitate pietei.
Reprezinta investitorii neinformati sau tranzactionarea algoritmica dezordonata.
"""
from __future__ import annotations
import numpy as np
from agents.base_agent import BaseAgent


class NoiseTrader(BaseAgent):
    """
    Strategie:
      - La fiecare pas, cu probabilitate trade_prob, decide sa tranzactioneze.
      - Directia (cumparare/vanzare) si marimea sunt aleatoare.
      - Pretul ordinului are o mica deviatie aleatoare fata de pretul curent.
    """

    def __init__(
        self,
        agent_id: int,
        model,
        initial_cash: float,
        initial_shares: int,
        trade_prob: float = 0.30,
        max_qty: int = 25,
        price_noise: float = 0.012,
    ):
        super().__init__(agent_id, model, initial_cash, initial_shares)
        self.trade_prob = trade_prob
        self.max_qty = max_qty
        self.price_noise = price_noise

    def step(self) -> None:
        self.record_wealth()

        if np.random.random() > self.trade_prob:
            return  # nu tranzactioneaza in acest pas

        price = self.model.stock.current_price
        side = np.random.choice(["buy", "sell"])
        qty = np.random.randint(1, self.max_qty + 1)
        dev = np.random.uniform(0, self.price_noise)

        if side == "buy":
            order_price = round(price * (1 + dev), 4)
            self.place_buy(order_price, qty)
        else:
            order_price = round(price * (1 - dev), 4)
            self.place_sell(order_price, qty)
