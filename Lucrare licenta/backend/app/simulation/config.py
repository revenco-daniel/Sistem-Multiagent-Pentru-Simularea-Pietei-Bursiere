from __future__ import annotations

from pydantic import BaseModel, Field


class SimulationConfig(BaseModel):
    agent_counts: dict[str, int] = Field(
        default_factory=lambda: {
            "retail_investor": 75,
            "institutional_investor": 15,
            "market_maker": 5,
            "broker_dealer": 5,
        }
    )
    initial_cash: dict[str, float] = Field(
        default_factory=lambda: {
            "retail_investor": 200_000.0,
            "institutional_investor": 3_500_000.0,
            "market_maker": 1_200_000.0,
            "broker_dealer": 300_000.0,
        }
    )
    initial_inventory: float = 0.0
    taker_fee_pct: float = 0.001
    maker_rebate_pct: float = 0.0004
    ticks_per_day: int = 30
    days_per_generation: int = 20
    max_generations: int = 10
    tournament_size: int = 3
    crossover_rate: float = 0.7
    mutation_rate: float = 0.1
    elite_count: int = 2
    stale_order_max_age: int = 6
    imbalance_window: int = 50
    price_band_pct: float = 0.006
    fundamental_band_pct: float = 1.5
    fundamental_initial_value: float = 100.0
    fundamental_mean_reversion: float = 0.01
    fundamental_volatility: float = 0.05
    random_seed: int | None = None
