from __future__ import annotations

from collections import deque

from app.market.order import Side, Trade


class MarketHistory:
    def __init__(self, imbalance_window: int = 50, max_buffered_ticks: int = 5000):
        self.price_history: list[float] = []
        self._trade_buffer: deque[Trade] = deque(maxlen=imbalance_window)
        self.max_buffered_ticks = max_buffered_ticks

    def record_tick(self, mark_price: float, trades: list[Trade]) -> None:
        self.price_history.append(mark_price)
        if len(self.price_history) > self.max_buffered_ticks:
            self.price_history.pop(0)
        for trade in trades:
            self._trade_buffer.append(trade)

    def recent_trade_imbalance(self) -> float:
        if not self._trade_buffer:
            return 0.0
        buy_volume = sum(t.quantity for t in self._trade_buffer if t.aggressor_side == Side.BUY)
        sell_volume = sum(t.quantity for t in self._trade_buffer if t.aggressor_side == Side.SELL)
        total = buy_volume + sell_volume
        if total <= 0:
            return 0.0
        return (buy_volume - sell_volume) / total

