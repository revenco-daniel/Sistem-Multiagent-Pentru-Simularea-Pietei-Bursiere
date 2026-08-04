from app.market.matching_engine import MatchingEngine
from app.market.order import Order, OrderType, Side
from app.market.order_book import OrderBook


def make_limit(agent_id: str, side: Side, price: float, qty: float, tick: int = 0) -> Order:
    return Order(agent_id=agent_id, side=side, order_type=OrderType.LIMIT, quantity=qty, price=price, created_tick=tick)


def make_market(agent_id: str, side: Side, qty: float, tick: int = 0) -> Order:
    return Order(agent_id=agent_id, side=side, order_type=OrderType.MARKET, quantity=qty, created_tick=tick)


def test_non_crossing_limit_order_rests_without_trades():
    book = OrderBook()
    engine = MatchingEngine()
    book.add_limit_order(make_limit("seller", Side.SELL, 101.0, 10))
    trades = engine.execute(make_limit("buyer", Side.BUY, 99.0, 10), book, tick=1)
    assert trades == []
    assert book.best_bid() == 99.0
    assert book.best_ask() == 101.0


def test_crossing_market_order_fully_fills_against_resting_limit():
    book = OrderBook()
    engine = MatchingEngine()
    book.add_limit_order(make_limit("seller", Side.SELL, 100.0, 10))
    trades = engine.execute(make_market("buyer", Side.BUY, 10), book, tick=1)
    assert len(trades) == 1
    trade = trades[0]
    assert trade.price == 100.0
    assert trade.quantity == 10
    assert trade.buy_agent_id == "buyer"
    assert trade.sell_agent_id == "seller"
    assert book.best_ask() is None


def test_partial_fill_leaves_remainder_resting():
    book = OrderBook()
    engine = MatchingEngine()
    book.add_limit_order(make_limit("seller", Side.SELL, 100.0, 10))
    trades = engine.execute(make_limit("buyer", Side.BUY, 100.0, 4), book, tick=1)
    assert len(trades) == 1
    assert trades[0].quantity == 4
    assert book.best_ask() == 100.0
    snap = book.depth_snapshot()
    assert snap["asks"] == [[100.0, 6]]


def test_incoming_order_larger_than_resting_walks_the_book():
    book = OrderBook()
    engine = MatchingEngine()
    book.add_limit_order(make_limit("s1", Side.SELL, 100.0, 5))
    book.add_limit_order(make_limit("s2", Side.SELL, 101.0, 5))
    trades = engine.execute(make_market("buyer", Side.BUY, 8), book, tick=1)
    assert len(trades) == 2
    assert trades[0].price == 100.0 and trades[0].quantity == 5
    assert trades[1].price == 101.0 and trades[1].quantity == 3
    snap = book.depth_snapshot()
    assert snap["asks"] == [[101.0, 2]]


def test_fifo_priority_within_price_level():
    book = OrderBook()
    engine = MatchingEngine()
    first = make_limit("first", Side.SELL, 100.0, 5)
    second = make_limit("second", Side.SELL, 100.0, 5)
    book.add_limit_order(first)
    book.add_limit_order(second)
    trades = engine.execute(make_market("buyer", Side.BUY, 5), book, tick=1)
    assert len(trades) == 1
    assert trades[0].sell_agent_id == "first"
    snap = book.depth_snapshot()
    assert snap["asks"] == [[100.0, 5]]


def test_market_order_with_insufficient_liquidity_only_partially_fills():
    book = OrderBook()
    engine = MatchingEngine()
    book.add_limit_order(make_limit("seller", Side.SELL, 100.0, 3))
    trades = engine.execute(make_market("buyer", Side.BUY, 10), book, tick=1)
    assert len(trades) == 1
    assert trades[0].quantity == 3
    assert book.best_ask() is None
