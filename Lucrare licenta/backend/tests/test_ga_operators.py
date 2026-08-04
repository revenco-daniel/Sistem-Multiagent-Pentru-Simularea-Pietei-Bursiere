import numpy as np

from app.agents.base import GeneSpec
from app.agents.factory import AgentFactory
from app.ga.crossover import arithmetic_crossover, uniform_crossover
from app.ga.evolution import Population
from app.ga.mutation import gaussian_mutate
from app.ga.selection import tournament_selection

RETAIL = "retail_investor"


def test_tournament_selection_returns_a_genome_from_the_pool():
    rng = np.random.default_rng(0)
    genomes = [np.array([1.0, 2.0]), np.array([3.0, 4.0]), np.array([5.0, 6.0])]
    fitnesses = [0.1, 0.9, 0.5]
    chosen = tournament_selection(genomes, fitnesses, rng, tournament_size=3)
    assert any(np.array_equal(chosen, g) for g in genomes)


def test_tournament_selection_favors_higher_fitness_over_many_draws():
    rng = np.random.default_rng(1)
    genomes = [np.array([0.0]), np.array([1.0]), np.array([2.0]), np.array([3.0])]
    fitnesses = [-5.0, -3.0, -1.0, 10.0]
    picks = [tournament_selection(genomes, fitnesses, rng, tournament_size=3)[0] for _ in range(200)]
    assert np.mean(picks) > 2.0


def test_arithmetic_crossover_child_is_between_parents_componentwise():
    rng = np.random.default_rng(2)
    p1 = np.array([0.0, 10.0, -5.0])
    p2 = np.array([10.0, 0.0, 5.0])
    child = arithmetic_crossover(p1, p2, rng)
    assert np.all(child >= np.minimum(p1, p2))
    assert np.all(child <= np.maximum(p1, p2))


def test_uniform_crossover_child_genes_come_from_one_parent_or_other():
    rng = np.random.default_rng(3)
    p1 = np.array([1.0, 2.0, 3.0])
    p2 = np.array([9.0, 8.0, 7.0])
    child = uniform_crossover(p1, p2, rng)
    for i in range(len(child)):
        assert child[i] == p1[i] or child[i] == p2[i]


def test_gaussian_mutate_respects_declared_bounds():
    rng = np.random.default_rng(4)
    spec = [GeneSpec("a", 0.0, 1.0), GeneSpec("b", -5.0, 5.0)]
    genome = np.array([0.5, 0.0])
    for _ in range(200):
        mutated = gaussian_mutate(genome, spec, rng, mutation_rate=1.0, sigma_fraction=2.0)
        assert 0.0 <= mutated[0] <= 1.0
        assert -5.0 <= mutated[1] <= 5.0


def test_evolve_generation_elitism_preserves_best_genome_unchanged():
    factory = AgentFactory(rng=np.random.default_rng(5))
    agents = factory.build_population(RETAIL, 6, initial_cash=10_000)
    rng = np.random.default_rng(6)
    population = Population(RETAIL, agents, factory, rng, elite_count=1, mutation_rate=0.0)

    fitnesses = [0.1, 0.5, -0.2, 0.9, 0.0, -0.5]
    best_genome = agents[3].genome.copy()

    new_agents = population.evolve_generation(fitnesses, initial_cash=10_000)

    assert len(new_agents) == len(agents)
    assert any(np.array_equal(a.genome, best_genome) for a in new_agents)


def test_evolve_generation_produces_correct_population_size():
    factory = AgentFactory(rng=np.random.default_rng(7))
    agents = factory.build_population("market_maker", 10, initial_cash=10_000)
    rng = np.random.default_rng(8)
    population = Population("market_maker", agents, factory, rng, elite_count=2)
    fitnesses = list(np.linspace(-1, 1, 10))
    new_agents = population.evolve_generation(fitnesses, initial_cash=10_000)
    assert len(new_agents) == 10
    assert len({a.agent_id for a in new_agents}) == 10
