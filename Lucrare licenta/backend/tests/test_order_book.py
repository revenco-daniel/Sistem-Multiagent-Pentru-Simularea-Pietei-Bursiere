from app.market.order import Order, OrderType, Side
from app.market.order_book import OrderBook


def make_limit(agent_id: str, side: Side, price: float, qty: float, tick: int = 0) -> Order:
    return Order(agent_id=agent_id, side=side, order_type=OrderType.LIMIT, quantity=qty, price=price, created_tick=tick)


def test_empty_book_has_no_best_prices():
    book = OrderBook()
    assert book.best_bid() is None
    assert book.best_ask() is None
    assert book.mid_price() is None
    assert book.spread() is None


def test_add_limit_order_sets_best_price():
    book = OrderBook()
    book.add_limit_order(make_limit("a1", Side.BUY, 99.0, 10))
    book.add_limit_order(make_limit("a2", Side.SELL, 101.0, 10))
    assert book.best_bid() == 99.0
    assert book.best_ask() == 101.0
    assert book.mid_price() == 100.0
    assert book.spread() == 2.0


def test_best_bid_is_highest_price_best_ask_is_lowest():
    book = OrderBook()
    book.add_limit_order(make_limit("a1", Side.BUY, 98.0, 5))
    book.add_limit_order(make_limit("a2", Side.BUY, 99.5, 5))
    book.add_limit_order(make_limit("a3", Side.BUY, 97.0, 5))
    book.add_limit_order(make_limit("b1", Side.SELL, 103.0, 5))
    book.add_limit_order(make_limit("b2", Side.SELL, 101.5, 5))
    assert book.best_bid() == 99.5
    assert book.best_ask() == 101.5


def test_cancel_order_removes_it_and_cleans_empty_level():
    book = OrderBook()
    order = make_limit("a1", Side.BUY, 99.0, 10)
    book.add_limit_order(order)
    assert book.cancel_order(order.order_id) is True
    assert book.best_bid() is None
    assert book.cancel_order(order.order_id) is False


def test_cancel_leaves_other_orders_on_same_level():
    book = OrderBook()
    o1 = make_limit("a1", Side.BUY, 99.0, 10)
    o2 = make_limit("a2", Side.BUY, 99.0, 5)
    book.add_limit_order(o1)
    book.add_limit_order(o2)
    book.cancel_order(o1.order_id)
    assert book.best_bid() == 99.0
    snap = book.depth_snapshot()
    assert snap["bids"] == [[99.0, 5]]


def test_depth_snapshot_aggregates_quantity_per_level_and_limits_levels():
    book = OrderBook()
    book.add_limit_order(make_limit("a1", Side.BUY, 99.0, 10))
    book.add_limit_order(make_limit("a2", Side.BUY, 99.0, 5))
    book.add_limit_order(make_limit("a3", Side.BUY, 98.0, 7))
    book.add_limit_order(make_limit("a4", Side.BUY, 97.0, 3))
    snap = book.depth_snapshot(n_levels=2)
    assert snap["bids"] == [[99.0, 15], [98.0, 7]]


def test_expire_stale_orders_removes_old_resting_orders():
    book = OrderBook()
    old = make_limit("a1", Side.BUY, 99.0, 10, tick=0)
    fresh = make_limit("a2", Side.BUY, 98.0, 10, tick=9)
    book.add_limit_order(old)
    book.add_limit_order(fresh)
    book.expire_stale_orders(current_tick=10, max_age=5)
    assert book.cancel_order(old.order_id) is False
    assert book.cancel_order(fresh.order_id) is True
