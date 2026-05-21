"""
Clasa de baza pentru toti agentii de pe piata.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from model import StockMarketModel


class BaseAgent:
    def __init__(
        self,
        agent_id: int,
        model: "StockMarketModel",
        initial_cash: float,
        initial_shares: int,
    ):
        self.unique_id = agent_id
        self.model = model
        self.cash: float = initial_cash
        self.shares: int = initial_shares
        self.trades_executed: int = 0
        self.wealth_history: list[float] = []

    # ------------------------------------------------------------------
    # Avere si verificari
    # ------------------------------------------------------------------

    @property
    def wealth(self) -> float:
        return self.cash + self.shares * self.model.stock.current_price

    def can_buy(self, price: float, quantity: int) -> bool:
        return quantity > 0 and self.cash >= price * quantity

    def can_sell(self, quantity: int) -> bool:
        return quantity > 0 and self.shares >= quantity

    def record_wealth(self) -> None:
        self.wealth_history.append(self.wealth)

    # ------------------------------------------------------------------
    # Plasare ordine (delegata catre model/order_book)
    # ------------------------------------------------------------------

    def place_buy(self, price: float, quantity: int) -> bool:
        if self.can_buy(price, quantity):
            self.model.order_book.add_order(self.unique_id, "buy", price, quantity)
            return True
        return False

    def place_sell(self, price: float, quantity: int) -> bool:
        if self.can_sell(quantity):
            self.model.order_book.add_order(self.unique_id, "sell", price, quantity)
            return True
        return False

    # ------------------------------------------------------------------
    # Executia tranzactiei (apelata de model dupa potrivire)
    # ------------------------------------------------------------------

    def on_trade(self, side: str, price: float, quantity: int) -> None:
        if side == "buy":
            self.cash -= price * quantity
            self.shares += quantity
        else:
            self.cash += price * quantity
            self.shares -= quantity
        self.trades_executed += 1

    def step(self) -> None:
        raise NotImplementedError
