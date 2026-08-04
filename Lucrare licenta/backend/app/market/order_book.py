from __future__ import annotations

import bisect
from collections import deque

from app.market.constants import FILL_EPSILON
from app.market.order import Order, Side


class OrderBook:
    def __init__(self) -> None:
        self._bid_prices: list[float] = []
        self._ask_prices: list[float] = []
        self._bids: dict[float, deque[Order]] = {}
        self._asks: dict[float, deque[Order]] = {}
        self._orders_by_id: dict[int, Order] = {}

    def _own_side(self, side: Side) -> tuple[dict[float, deque[Order]], list[float]]:
        return (self._bids, self._bid_prices) if side == Side.BUY else (self._asks, self._ask_prices)

    def _opposite_side(self, side: Side) -> tuple[dict[float, deque[Order]], list[float]]:
        return (self._asks, self._ask_prices) if side == Side.BUY else (self._bids, self._bid_prices)

    def best_bid(self) -> float | None:
        return self._bid_prices[-1] if self._bid_prices else None

    def best_ask(self) -> float | None:
        return self._ask_prices[0] if self._ask_prices else None

    def mid_price(self) -> float | None:
        bb, ba = self.best_bid(), self.best_ask()
        if bb is not None and ba is not None:
            return (bb + ba) / 2
        return bb if bb is not None else ba

    def spread(self) -> float | None:
        bb, ba = self.best_bid(), self.best_ask()
        if bb is None or ba is None:
            return None
        return ba - bb

    def add_limit_order(self, order: Order) -> None:
        book, prices = self._own_side(order.side)
        if order.price not in book:
            book[order.price] = deque()
            bisect.insort(prices, order.price)
        book[order.price].append(order)
        self._orders_by_id[order.order_id] = order

    def cancel_order(self, order_id: int) -> bool:
        order = self._orders_by_id.pop(order_id, None)
        if order is None:
            return False
        book, prices = self._own_side(order.side)
        level = book.get(order.price)
        if level is None:
            return False
        try:
            level.remove(order)
        except ValueError:
            return False
        if not level:
            del book[order.price]
            idx = bisect.bisect_left(prices, order.price)
            if idx < len(prices) and prices[idx] == order.price:
                prices.pop(idx)
        return True

    def peek_opposite_top(self, side: Side) -> Order | None:
        book, prices = self._opposite_side(side)
        if not prices:
            return None
        price = prices[0] if side == Side.BUY else prices[-1]
        return book[price][0]

    def opposite_best_price(self, side: Side) -> float | None:
        return self.best_ask() if side == Side.BUY else self.best_bid()

    def pop_opposite_top(self, side: Side) -> None:
        book, prices = self._opposite_side(side)
        price = prices[0] if side == Side.BUY else prices[-1]
        level = book[price]
        resting = level.popleft()
        self._orders_by_id.pop(resting.order_id, None)
        if not level:
            del book[price]
            if side == Side.BUY:
                prices.pop(0)
            else:
                prices.pop()

    def depth_snapshot(self, n_levels: int = 5) -> dict:
        bid_levels = list(reversed(self._bid_prices))[:n_levels]
        ask_levels = self._ask_prices[:n_levels]
        return {
            "bids": [[p, sum(o.remaining_quantity for o in self._bids[p])] for p in bid_levels],
            "asks": [[p, sum(o.remaining_quantity for o in self._asks[p])] for p in ask_levels],
        }

    def expire_stale_orders(self, current_tick: int, max_age: int) -> None:
        stale_ids = [
            order_id
            for order_id, order in self._orders_by_id.items()
            if current_tick - order.created_tick > max_age
        ]
        for order_id in stale_ids:
            self.cancel_order(order_id)
