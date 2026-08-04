from __future__ import annotations

from app.market.order import Order, OrderType, Side, Trade
from app.market.order_book import FILL_EPSILON, OrderBook


class MatchingEngine:
    def execute(self, order: Order, book: OrderBook, tick: int) -> list[Trade]:
        trades = self._match(order, book, tick)
        if order.order_type == OrderType.LIMIT and order.remaining_quantity > FILL_EPSILON:
            book.add_limit_order(order)
        return trades

    def _match(self, order: Order, book: OrderBook, tick: int) -> list[Trade]:
        trades: list[Trade] = []
        while order.remaining_quantity > FILL_EPSILON:
            opposite_price = book.opposite_best_price(order.side)
            if opposite_price is None:
                break
            if order.order_type == OrderType.LIMIT:
                crosses = order.price >= opposite_price if order.side == Side.BUY else order.price <= opposite_price
                if not crosses:
                    break

            resting = book.peek_opposite_top(order.side)
            assert resting is not None
            fill_qty = min(order.remaining_quantity, resting.remaining_quantity)

            buy_order_id = order.order_id if order.side == Side.BUY else resting.order_id
            sell_order_id = resting.order_id if order.side == Side.BUY else order.order_id
            buy_agent_id = order.agent_id if order.side == Side.BUY else resting.agent_id
            sell_agent_id = resting.agent_id if order.side == Side.BUY else order.agent_id

            trades.append(
                Trade(
                    price=opposite_price,
                    quantity=fill_qty,
                    buy_order_id=buy_order_id,
                    sell_order_id=sell_order_id,
                    buy_agent_id=buy_agent_id,
                    sell_agent_id=sell_agent_id,
                    tick=tick,
                    aggressor_side=order.side,
                )
            )

            order.remaining_quantity -= fill_qty
            resting.remaining_quantity -= fill_qty
            if resting.remaining_quantity <= FILL_EPSILON:
                book.pop_opposite_top(order.side)

        return trades
