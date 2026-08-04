from __future__ import annotations

from app.agents.base import Agent, GeneSpec, nudge_toward_bound
from app.agents.observation import Observation
from app.market.order import Order, OrderType, Side


class RetailInvestor(Agent):
    archetype = "retail_investor"
    genome_spec = [
        GeneSpec("sentiment_sensitivity", 0.0, 3.0),
        GeneSpec("herding_factor", 0.0, 3.0),
        GeneSpec("fomo_sensitivity", 0.0, 1.0),
        GeneSpec("overreaction_sensitivity", 0.0, 1.0),
        GeneSpec("momentum_window", 2, 20),
        GeneSpec("order_size_mean", 1.0, 20.0),
        GeneSpec("risk_aversion", 0.0, 2.0),
    ]
    max_short_inventory = 0.0

    baseline_noise_probability = 0.08
    momentum_noise_std = 0.04
    imbalance_noise_std = 0.6
    shock_noise_std = 0.02
    ACTIVITY_TIERS = (
        (0.20, 0.40, 0.60),
        (0.50, 0.10, 0.20),
        (0.30, 0.01, 0.05),
    )
    max_exposure_multiple = 1.5
    threshold_base = 0.02

    def __init__(self, agent_id: str, genome, initial_cash: float, initial_inventory: float = 0.0, rng=None):
        super().__init__(agent_id, genome, initial_cash, initial_inventory, rng)
        self.herd_weight = 0.5
        draw = self.rng.random()
        cumulative = 0.0
        low, high = self.ACTIVITY_TIERS[-1][1], self.ACTIVITY_TIERS[-1][2]
        for weight, tier_low, tier_high in self.ACTIVITY_TIERS:
            cumulative += weight
            if draw < cumulative:
                low, high = tier_low, tier_high
                break
        self.activity_fraction = low + self.rng.random() * (high - low)

    def decide(self, observation: Observation, tick: int) -> Order | None:
        snap = observation.snapshot
        window = max(2, int(round(self.params["momentum_window"])))
        history = snap.price_history[-window:]

        if len(history) >= 2 and history[0] > 0 and snap.mid_price > 0:
            momentum = (history[-1] - history[0]) / history[0]
            momentum += self.rng.normal(0.0, self.momentum_noise_std)

            recent_high = max(history)
            recent_low = min(history)
            price_range = recent_high - recent_low
            signed_proximity = (2 * (history[-1] - recent_low) / price_range - 1.0) if price_range > 0 else 0.0
            chase_score = self.params["fomo_sensitivity"] * momentum * signed_proximity

            shock = (history[-1] - history[-2]) / history[-2] if history[-2] > 0 else 0.0
            shock += self.rng.normal(0.0, self.shock_noise_std)
            overreaction_score = self.params["overreaction_sensitivity"] * shock

            imbalance = snap.recent_trade_imbalance + self.rng.normal(0.0, self.imbalance_noise_std)
            score = (
                self.params["sentiment_sensitivity"] * momentum
                + self.params["herding_factor"] * self.herd_weight * imbalance
                + chase_score
                + overreaction_score
            )
            score *= 0.5 + observation.confidence

            threshold = self.threshold_base * (1.0 + self.params["risk_aversion"])
            exposure = observation.own_inventory * snap.mid_price
            max_exposure = self.max_exposure_multiple * self.initial_wealth
            if abs(score) >= threshold and not (score > 0 and exposure >= max_exposure):
                side = Side.BUY if score > 0 else Side.SELL
                size = self.params["order_size_mean"] * observation.confidence / (1.0 + self.params["risk_aversion"])
                return self.make_order(side, OrderType.MARKET, size, tick, clamp_price_hint=snap.mid_price)

        if self.rng.random() < self.baseline_noise_probability:
            side = Side.BUY if self.rng.random() < 0.5 else Side.SELL
            size = max(1.0, self.params["order_size_mean"] * 0.3)
            return self.make_order(side, OrderType.MARKET, size, tick, clamp_price_hint=snap.mid_price)

        return None

    def within_lifetime_update(self, pnl_delta: float, learning_rate: float = 0.1, crowd_return: float = 0.0) -> None:
        super().within_lifetime_update(pnl_delta, learning_rate)
        crowd_sign = 1.0 if crowd_return > 0 else (-1.0 if crowd_return < 0 else 0.0)
        self.herd_weight = nudge_toward_bound(self.herd_weight, crowd_sign, learning_rate)

    def reset_for_new_generation(self, initial_cash: float, initial_inventory: float = 0.0) -> None:
        super().reset_for_new_generation(initial_cash, initial_inventory)
        self.herd_weight = 0.5
