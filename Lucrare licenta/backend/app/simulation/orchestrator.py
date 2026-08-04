from __future__ import annotations

from typing import Callable

import numpy as np

from app.agents.base import Agent
from app.agents.factory import AgentFactory
from app.ga.evolution import Population
from app.ga.fitness import compute_fitness, summarize_fitness
from app.market.constants import MIN_PRICE
from app.market.matching_engine import MatchingEngine
from app.market.order import OrderType, Side
from app.market.order_book import OrderBook
from app.simulation.config import SimulationConfig
from app.simulation.fundamental_process import FundamentalValueProcess
from app.simulation.metrics import MarketHistory


class SimulationOrchestrator:
    def __init__(
        self,
        config: SimulationConfig,
        on_tick: Callable[[dict], None] | None = None,
        on_generation_end: Callable[[dict], None] | None = None,
    ):
        self.config = config
        self.rng = np.random.default_rng(config.random_seed)
        self.factory = AgentFactory(self.rng)
        self.engine = MatchingEngine()
        self.book = OrderBook()
        self.history = MarketHistory(imbalance_window=config.imbalance_window)
        self.fundamental = FundamentalValueProcess(
            initial_value=config.fundamental_initial_value,
            mean_reversion=config.fundamental_mean_reversion,
            volatility=config.fundamental_volatility,
            rng=self.rng,
        )
        self.on_tick = on_tick
        self.on_generation_end = on_generation_end

        self.tick = 0
        self.day = 0
        self.generation = 0
        self.status = "idle"

        populations_agents = self.factory.build_all(config.agent_counts, config.initial_cash, config.initial_inventory)
        self.populations: dict[str, Population] = {
            archetype: Population(
                archetype,
                agents,
                self.factory,
                self.rng,
                tournament_size=config.tournament_size,
                crossover_rate=config.crossover_rate,
                mutation_rate=config.mutation_rate,
                elite_count=config.elite_count,
            )
            for archetype, agents in populations_agents.items()
        }

        self._last_mark_price = config.fundamental_initial_value
        self.history.price_history.append(self._last_mark_price)

    def _all_agents(self) -> list[Agent]:
        return [agent for population in self.populations.values() for agent in population.agents]

    def _build_snapshot(self):
        from app.agents.observation import MarketSnapshot

        mid = self.book.mid_price()
        if mid is None:
            mid = self._last_mark_price
        depth = self.book.depth_snapshot(n_levels=5)
        return MarketSnapshot(
            tick=self.tick,
            day=self.day,
            mid_price=mid,
            best_bid=self.book.best_bid(),
            best_ask=self.book.best_ask(),
            bid_depth=depth["bids"],
            ask_depth=depth["asks"],
            fundamental_value=self.fundamental.value,
            price_history=list(self.history.price_history),
            recent_trade_imbalance=self.history.recent_trade_imbalance(),
        )

    def _apply_price_band(self, order, reference_price: float):
        if reference_price <= 0:
            return order
        tick_upper = max(reference_price * (1 + self.config.price_band_pct), reference_price + MIN_PRICE)
        tick_lower = max(MIN_PRICE, min(reference_price * (1 - self.config.price_band_pct), reference_price - MIN_PRICE))
        fundamental = self.fundamental.value
        fund_upper = fundamental * (1 + self.config.fundamental_band_pct)
        fund_lower = max(MIN_PRICE, fundamental * (1 - self.config.fundamental_band_pct))
        upper = min(tick_upper, fund_upper)
        lower = max(tick_lower, fund_lower)
        if upper < lower:
            upper = lower = max(fund_lower, min(fund_upper, reference_price))

        if order.order_type == OrderType.MARKET:
            order.order_type = OrderType.LIMIT
            order.price = round(upper if order.side == Side.BUY else lower, 2)
        elif order.price is not None:
            order.price = round(min(upper, max(lower, order.price)), 2)
        return order

    def _apply_maker_taker_fees(self, trade, buyer: Agent | None, seller: Agent | None) -> None:
        notional = trade.price * trade.quantity
        taker, maker = (buyer, seller) if trade.aggressor_side == Side.BUY else (seller, buyer)
        if taker is not None:
            taker.cash -= notional * self.config.taker_fee_pct
        if maker is not None:
            maker.cash += notional * self.config.maker_rebate_pct

    def step_tick(self) -> dict:
        self.fundamental.step()
        agents = self._all_agents()
        agents_by_id = {agent.agent_id: agent for agent in agents}

        activation_order = list(agents)
        self.rng.shuffle(activation_order)

        pre_mark = self.book.mid_price() or self._last_mark_price
        pre_wealth = {agent.agent_id: agent.wealth(pre_mark) for agent in agents}

        all_trades = []
        for agent in activation_order:
            if agent.activity_fraction < 1.0 and self.rng.random() > agent.activity_fraction:
                continue
            snapshot = self._build_snapshot()
            observation = agent.observe(snapshot)
            order = agent.decide(observation, self.tick)
            if order is None:
                continue
            order = self._apply_price_band(order, pre_mark)
            trades = self.engine.execute(order, self.book, self.tick)
            for trade in trades:
                buyer = agents_by_id.get(trade.buy_agent_id)
                seller = agents_by_id.get(trade.sell_agent_id)
                if buyer is not None:
                    buyer.apply_trade(Side.BUY, trade.price, trade.quantity)
                if seller is not None:
                    seller.apply_trade(Side.SELL, trade.price, trade.quantity)
                self._apply_maker_taker_fees(trade, buyer, seller)
            all_trades.extend(trades)

        mark_price = all_trades[-1].price if all_trades else (self.book.mid_price() or pre_mark)
        self._last_mark_price = mark_price
        self.history.record_tick(mark_price, all_trades)

        for agent in agents:
            pnl_delta = agent.wealth(mark_price) - pre_wealth[agent.agent_id]
            agent.within_lifetime_update(pnl_delta)

        self.book.expire_stale_orders(self.tick, self.config.stale_order_max_age)

        tick_event = {
            "type": "tick",
            "generation": self.generation,
            "day": self.day,
            "tick": self.tick,
            "price": mark_price,
            "fundamental_value": self.fundamental.value,
            "best_bid": self.book.best_bid(),
            "best_ask": self.book.best_ask(),
            "volume": sum(t.quantity for t in all_trades),
            "order_book_snapshot": self.book.depth_snapshot(5),
            "trades": [{"price": t.price, "quantity": t.quantity} for t in all_trades],
        }
        if self.on_tick:
            self.on_tick(tick_event)
        self.tick += 1
        return tick_event

    def step_day(self) -> None:
        for _ in range(self.config.ticks_per_day):
            self.step_tick()
        self.day += 1

    def finish_generation(self) -> dict:
        mark_price = self._last_mark_price
        fitness_stats: dict = {}
        genome_summary: dict = {}
        wealth_distribution: dict = {}

        for archetype, population in self.populations.items():
            fitnesses = [compute_fitness(agent, mark_price) for agent in population.agents]
            fitness_stats[archetype] = summarize_fitness(fitnesses)
            wealth_distribution[archetype] = [agent.wealth(mark_price) for agent in population.agents]
            genome_summary[archetype] = self._summarize_genomes(population)

            population.evolve_generation(fitnesses, self.config.initial_cash[archetype], self.config.initial_inventory)

        self.generation += 1
        generation_event = {
            "type": "generation_end",
            "generation": self.generation,
            "fitness_stats": fitness_stats,
            "genome_summary": genome_summary,
            "wealth_distribution": wealth_distribution,
        }
        if self.on_generation_end:
            self.on_generation_end(generation_event)
        return generation_event

    def run_generation(self) -> dict:
        for _ in range(self.config.days_per_generation):
            self.step_day()
        return self.finish_generation()

    @staticmethod
    def _summarize_genomes(population: Population) -> dict:
        agent_cls = type(population.agents[0])
        genomes = np.array([agent.genome for agent in population.agents])
        return {
            spec.name: {"mean": float(genomes[:, i].mean()), "std": float(genomes[:, i].std())}
            for i, spec in enumerate(agent_cls.genome_spec)
        }

    def run(self) -> None:
        self.status = "running"
        for _ in range(self.config.max_generations):
            self.run_generation()
        self.status = "completed"
