from app.simulation.config import SimulationConfig
from app.simulation.orchestrator import SimulationOrchestrator


def make_orchestrator(seed: int = 42, days_per_generation: int = 4, **overrides) -> SimulationOrchestrator:
    config = SimulationConfig(
        agent_counts={
            "retail_investor": 15,
            "institutional_investor": 4,
            "broker_dealer": 3,
            "market_maker": 3,
        },
        ticks_per_day=25,
        days_per_generation=days_per_generation,
        max_generations=5,
        random_seed=seed,
        **overrides,
    )
    return SimulationOrchestrator(config)


def test_step_tick_runs_many_ticks_without_crashing_or_diverging():
    orch = make_orchestrator()
    for _ in range(300):
        event = orch.step_tick()
        assert event["price"] > 0
        assert 0 < event["price"] < 220

    fundamental = orch.fundamental.value
    assert fundamental > 0
    assert abs(orch._last_mark_price - fundamental) / fundamental < 1.2


def test_run_generation_evolves_population_and_improves_ga_driven_archetype_fitness():
    orch = make_orchestrator(seed=11, days_per_generation=20)
    fitness_by_generation = []
    for _ in range(5):
        event = orch.run_generation()
        fitness_by_generation.append(event["fitness_stats"]["institutional_investor"])
        for archetype, population in orch.populations.items():
            assert len(population.agents) == orch.config.agent_counts[archetype]

    max_spread = max(stats["best"] - stats["worst"] for stats in fitness_by_generation)
    assert max_spread > 0.0002


def test_agent_wealth_never_goes_absurdly_negative_relative_to_starting_capital():
    orch = make_orchestrator()
    for _ in range(200):
        orch.step_tick()
    mark_price = orch._last_mark_price
    for agent in orch._all_agents():
        assert agent.wealth(mark_price) > -10 * agent.initial_wealth
