import numpy as np

from app.agents.broker_dealer import BrokerDealer
from app.agents.institutional_investor import InstitutionalInvestor
from app.agents.market_maker import MarketMaker
from app.agents.observation import MarketSnapshot, Observation
from app.agents.retail_investor import RetailInvestor
from app.market.order import Side


def make_snapshot(price_history, mid_price=None, recent_trade_imbalance=0.0, fundamental_value=100.0):
    return MarketSnapshot(
        tick=len(price_history),
        day=0,
        mid_price=mid_price if mid_price is not None else price_history[-1],
        best_bid=price_history[-1] - 0.5,
        best_ask=price_history[-1] + 0.5,
        bid_depth=[],
        ask_depth=[],
        fundamental_value=fundamental_value,
        price_history=price_history,
        recent_trade_imbalance=recent_trade_imbalance,
    )


def make_observation(agent, snapshot):
    return agent.observe(snapshot)


def test_retail_investor_buys_on_strong_upward_momentum():
    genome = np.array([2.0, 0.0, 0.0, 0.0, 5, 10.0, 0.2])
    agent = RetailInvestor("r1", genome, initial_cash=100_000)
    history = [100, 101, 103, 106, 110]
    snap = make_snapshot(history)
    order = agent.decide(make_observation(agent, snap), tick=1)
    assert order is not None
    assert order.side == Side.BUY


def test_retail_investor_sells_on_strong_downward_momentum():
    genome = np.array([2.0, 0.0, 0.0, 0.0, 5, 10.0, 0.2])
    agent = RetailInvestor("r1", genome, initial_cash=100_000, initial_inventory=50)
    history = [110, 106, 103, 101, 100]
    snap = make_snapshot(history)
    order = agent.decide(make_observation(agent, snap), tick=1)
    assert order is not None
    assert order.side == Side.SELL


class _NeverRandom:
    def random(self, *args, **kwargs):
        return 1.0

    def normal(self, *args, **kwargs):
        return 0.0


def test_retail_investor_holds_when_signal_is_weak():
    genome = np.array([0.1, 0.1, 0.0, 0.0, 5, 10.0, 1.0])
    agent = RetailInvestor("r1", genome, initial_cash=100_000, rng=_NeverRandom())
    history = [100, 100.1, 100.0, 100.1, 100.0]
    snap = make_snapshot(history)
    order = agent.decide(make_observation(agent, snap), tick=1)
    assert order is None


def test_retail_investor_cannot_sell_more_than_inventory():
    genome = np.array([3.0, 0.0, 0.0, 0.0, 3, 50.0, 0.0])
    agent = RetailInvestor("r1", genome, initial_cash=100_000, initial_inventory=2)
    history = [110, 106, 103, 100, 90]
    snap = make_snapshot(history)
    order = agent.decide(make_observation(agent, snap), tick=1)
    assert order is not None
    assert order.side == Side.SELL
    assert order.quantity <= 2


def test_herd_weight_adapts_toward_crowd_performance():
    genome = np.array([1.0, 1.0, 0.0, 0.0, 5, 10.0, 0.5])
    agent = RetailInvestor("r1", genome, initial_cash=100_000)
    start = agent.herd_weight
    agent.within_lifetime_update(pnl_delta=0.0, crowd_return=0.05)
    assert agent.herd_weight > start


def test_retail_investor_fomo_amplifies_buying_near_recent_high():
    history = [100, 100.5, 101, 101.3, 101.5]
    snap = make_snapshot(history)

    baseline_genome = np.array([0.3, 0.0, 0.0, 0.0, 5, 10.0, 0.5])
    baseline_agent = RetailInvestor("r1", baseline_genome, initial_cash=100_000, rng=_NeverRandom())
    assert baseline_agent.decide(baseline_agent.observe(snap), tick=1) is None

    fomo_genome = np.array([0.3, 0.0, 3.0, 0.0, 5, 10.0, 0.5])
    fomo_agent = RetailInvestor("r2", fomo_genome, initial_cash=100_000, rng=_NeverRandom())
    fomo_order = fomo_agent.decide(fomo_agent.observe(snap), tick=1)
    assert fomo_order is not None
    assert fomo_order.side == Side.BUY


def test_retail_investor_overreacts_to_sudden_last_tick_shock():
    history = [100, 102, 99, 101, 98, 101]
    snap = make_snapshot(history)

    baseline_genome = np.array([0.3, 0.0, 0.0, 0.0, 6, 10.0, 0.5])
    baseline_agent = RetailInvestor("r1", baseline_genome, initial_cash=100_000, rng=_NeverRandom())
    assert baseline_agent.decide(baseline_agent.observe(snap), tick=1) is None

    overreaction_genome = np.array([0.3, 0.0, 0.0, 3.0, 6, 10.0, 0.5])
    overreaction_agent = RetailInvestor("r2", overreaction_genome, initial_cash=100_000, rng=_NeverRandom())
    overreaction_order = overreaction_agent.decide(overreaction_agent.observe(snap), tick=1)
    assert overreaction_order is not None
    assert overreaction_order.side == Side.BUY


def test_institutional_investor_slices_large_buy_order_across_multiple_ticks():
    genome = np.array([2.0, 100.0, 5, 0.02, 1.0, 1])
    agent = InstitutionalInvestor("i1", genome, initial_cash=1_000_000)
    snap = make_snapshot([100] * 5, mid_price=90.0, fundamental_value=110.0)

    order1 = agent.decide(agent.observe(snap), tick=1)
    assert order1 is not None and order1.side == Side.BUY
    remaining_after_first = agent._exec_remaining_slices
    assert remaining_after_first > 0

    order2 = agent.decide(agent.observe(snap), tick=2)
    assert order2 is not None and order2.side == Side.BUY
    assert agent._exec_remaining_slices == remaining_after_first - 1


def test_institutional_investor_holds_when_near_fundamental_target():
    genome = np.array([2.0, 100.0, 5, 0.05, 1.0, 1])
    agent = InstitutionalInvestor("i1", genome, initial_cash=1_000_000, initial_inventory=3.0)
    snap = make_snapshot([100] * 5, mid_price=100.0, fundamental_value=100.5)
    order = agent.decide(agent.observe(snap), tick=1)
    assert order is None


def test_institutional_investor_can_short_sell_to_counteract_overvaluation():
    genome = np.array([2.0, 100.0, 3, 0.01, 1.0, 1])
    agent = InstitutionalInvestor("i1", genome, initial_cash=1_000_000, initial_inventory=10.0)
    snap = make_snapshot([100] * 5, mid_price=110.0, fundamental_value=80.0)
    order = agent.decide(agent.observe(snap), tick=1)
    assert order is not None
    assert order.side == Side.SELL
    assert order.quantity > 10.0
    assert order.quantity <= agent.inventory + agent.max_short_inventory


def test_institutional_investor_signal_smoothing_ignores_a_transient_spike():
    history = [100] * 9 + [110]
    snap = make_snapshot(history, mid_price=110.0, fundamental_value=100.0)

    robust_genome = np.array([2.0, 100.0, 3, 0.05, 1.0, 10])
    robust_agent = InstitutionalInvestor("i1", robust_genome, initial_cash=1_000_000)
    assert robust_agent.decide(robust_agent.observe(snap), tick=1) is None

    reactive_genome = np.array([2.0, 100.0, 3, 0.05, 1.0, 1])
    reactive_agent = InstitutionalInvestor("i2", reactive_genome, initial_cash=1_000_000)
    order = reactive_agent.decide(reactive_agent.observe(snap), tick=1)
    assert order is not None
    assert order.side == Side.SELL


def test_broker_dealer_internalizes_client_flow_preserving_cash_inventory_consistency():
    genome = np.array([0.2, 10.0, 0.9, 1.0])
    agent = BrokerDealer("b1", genome, initial_cash=100_000)
    snap = make_snapshot([100] * 5, mid_price=100.0, recent_trade_imbalance=0.8)
    order = agent.decide(agent.observe(snap), tick=1)

    assert agent.inventory < 0
    assert agent.cash > 100_000
    assert order is not None
    assert order.side == Side.BUY


def test_broker_dealer_does_not_hedge_when_inventory_risk_is_low():
    genome = np.array([0.2, 100.0, 0.1, 1.0])
    agent = BrokerDealer("b1", genome, initial_cash=100_000)
    snap = make_snapshot([100] * 5, mid_price=100.0, recent_trade_imbalance=0.1)
    order = agent.decide(agent.observe(snap), tick=1)
    assert order is None


def test_market_maker_alternates_bid_and_ask_across_activations():
    genome = np.array([0.4, 0.5, 10.0, 1.0])
    agent = MarketMaker("m1", genome, initial_cash=1_000_000)
    snap = make_snapshot([100, 100, 100, 100, 100], mid_price=100.0)

    order1 = agent.decide(agent.observe(snap), tick=1)
    order2 = agent.decide(agent.observe(snap), tick=2)

    assert order1 is not None and order2 is not None
    assert {order1.side, order2.side} == {Side.BUY, Side.SELL}
    buy_order = order1 if order1.side == Side.BUY else order2
    sell_order = order1 if order1.side == Side.SELL else order2
    assert buy_order.price < 100.0 < sell_order.price


def test_market_maker_quotes_widen_with_volatility():
    genome = np.array([0.2, 0.0, 10.0, 3.0])
    calm = MarketMaker("m1", genome, initial_cash=1_000_000)
    volatile = MarketMaker("m2", genome, initial_cash=1_000_000)

    calm_snap = make_snapshot([100, 100, 100, 100, 100], mid_price=100.0)
    volatile_snap = make_snapshot([100, 105, 97, 108, 100], mid_price=100.0)

    calm_order = calm.decide(calm.observe(calm_snap), tick=1)
    volatile_order = volatile.decide(volatile.observe(volatile_snap), tick=1)

    assert calm_order is not None and volatile_order is not None
    assert abs(volatile_order.price - 100.0) > abs(calm_order.price - 100.0)


def test_market_maker_skews_quotes_away_from_inventory():
    genome = np.array([0.2, 1.0, 10.0, 0.0])
    long_agent = MarketMaker("m1", genome, initial_cash=1_000_000, initial_inventory=50.0)
    flat_agent = MarketMaker("m2", genome, initial_cash=1_000_000, initial_inventory=0.0)
    snap = make_snapshot([100, 100, 100, 100, 100], mid_price=100.0)

    long_order = long_agent.decide(long_agent.observe(snap), tick=1)
    flat_order = flat_agent.decide(flat_agent.observe(snap), tick=1)

    assert long_order is not None and flat_order is not None
    assert long_order.side == Side.BUY and flat_order.side == Side.BUY
    assert long_order.price < flat_order.price
