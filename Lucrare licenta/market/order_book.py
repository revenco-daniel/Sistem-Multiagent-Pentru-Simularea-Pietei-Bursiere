"""
Registrul de ordine (Order Book) cu prioritate pret-timp.
Implementeaza o licitatie periodica (call auction): ordinele sunt colectate
pe toata durata unui pas, apoi sunt potrivite o singura data la sfarsitul pasului.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Order:
    agent_id: int
    side: str        # 'buy' sau 'sell'
    price: float
    quantity: int
    timestamp: int


@dataclass
class Trade:
    buyer_id: int
    seller_id: int
    price: float
    quantity: int
    timestamp: int


class OrderBook:
    def __init__(self):
        self.bids: List[Order] = []
        self.asks: List[Order] = []
        self.all_trades: List[Trade] = []
        self._timestamp: int = 0

    # ------------------------------------------------------------------
    # Adaugare ordine
    # ------------------------------------------------------------------

    def add_order(self, agent_id: int, side: str, price: float, quantity: int) -> None:
        if quantity <= 0 or price <= 0:
            return
        order = Order(
            agent_id=agent_id,
            side=side,
            price=round(price, 4),
            quantity=int(quantity),
            timestamp=self._timestamp,
        )
        self._timestamp += 1
        if side == "buy":
            self.bids.append(order)
        else:
            self.asks.append(order)

    # ------------------------------------------------------------------
    # Potrivire ordine (call auction)
    # ------------------------------------------------------------------

    def match(self) -> List[Trade]:
        """Potriveste ordinele cu prioritate pret-timp si returneaza tranzactiile."""
        self.bids.sort(key=lambda o: (-o.price, o.timestamp))
        self.asks.sort(key=lambda o: (o.price, o.timestamp))

        new_trades: List[Trade] = []

        while self.bids and self.asks:
            best_bid = self.bids[0]
            best_ask = self.asks[0]

            if best_bid.price < best_ask.price:
                break

            # Pret de executie: media dintre bid si ask
            exec_price = round((best_bid.price + best_ask.price) / 2, 4)
            exec_qty = min(best_bid.quantity, best_ask.quantity)

            trade = Trade(
                buyer_id=best_bid.agent_id,
                seller_id=best_ask.agent_id,
                price=exec_price,
                quantity=exec_qty,
                timestamp=self._timestamp,
            )
            new_trades.append(trade)
            self.all_trades.append(trade)

            best_bid.quantity -= exec_qty
            best_ask.quantity -= exec_qty

            if best_bid.quantity == 0:
                self.bids.pop(0)
            if best_ask.quantity == 0:
                self.asks.pop(0)

        return new_trades

    # ------------------------------------------------------------------
    # Curatarea cartii la inceputul unui nou pas
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """Sterge ordinele nesatisfacute. Istoricul tranzactiilor este pastrat."""
        self.bids.clear()
        self.asks.clear()

    # ------------------------------------------------------------------
    # Proprietati
    # ------------------------------------------------------------------

    @property
    def best_bid(self) -> Optional[float]:
        return max((o.price for o in self.bids), default=None)

    @property
    def best_ask(self) -> Optional[float]:
        return min((o.price for o in self.asks), default=None)

    @property
    def spread(self) -> Optional[float]:
        b, a = self.best_bid, self.best_ask
        return round(a - b, 4) if b is not None and a is not None else None

    @property
    def mid_price(self) -> Optional[float]:
        b, a = self.best_bid, self.best_ask
        if b is not None and a is not None:
            return (b + a) / 2
        return b or a
