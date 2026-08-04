import numpy as np

from app.agents.factory import ARCHETYPES, AgentFactory
from app.simulation.fundamental_process import FundamentalValueProcess


def test_build_population_creates_requested_count_with_unique_ids():
    factory = AgentFactory(rng=np.random.default_rng(0))
    agents = factory.build_population("retail_investor", 5, initial_cash=10_000)
    assert len(agents) == 5
    assert len({a.agent_id for a in agents}) == 5
    assert all(a.archetype == "retail_investor" for a in agents)


def test_build_population_genomes_respect_declared_bounds():
    factory = AgentFactory(rng=np.random.default_rng(1))
    agents = factory.build_population("market_maker", 20, initial_cash=10_000)
    agent_cls = ARCHETYPES["market_maker"]
    for agent in agents:
        for value, spec in zip(agent.genome, agent_cls.genome_spec):
            assert spec.low <= value <= spec.high


def test_build_all_covers_every_requested_archetype():
    factory = AgentFactory(rng=np.random.default_rng(2))
    counts = {"retail_investor": 3, "institutional_investor": 2, "broker_dealer": 1, "market_maker": 1}
    initial_cash = {archetype: 10_000 for archetype in counts}
    populations = factory.build_all(counts, initial_cash=initial_cash)
    assert {k: len(v) for k, v in populations.items()} == counts


def test_fundamental_process_stays_positive_and_mean_reverts_over_many_steps():
    process = FundamentalValueProcess(initial_value=100.0, mean_reversion=0.05, volatility=0.5, rng=np.random.default_rng(3))
    values = [process.step() for _ in range(2000)]
    assert all(v > 0 for v in values)
    assert abs(np.mean(values[-500:]) - 100.0) < 5.0
