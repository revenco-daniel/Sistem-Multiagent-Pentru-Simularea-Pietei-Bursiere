from __future__ import annotations

from pydantic import BaseModel

from app.simulation.config import SimulationConfig

_config_defaults = SimulationConfig()


class CreateSimulationRequest(BaseModel):
    config: SimulationConfig = SimulationConfig()


class CreateSimulationResponse(BaseModel):
    simulation_id: str


class SimulationStatusResponse(BaseModel):
    simulation_id: str
    status: str
    tick: int
    day: int
    generation: int


class HistoryResponse(BaseModel):
    ticks: list[dict]
    generations: list[dict]


class StylizedFactsRequest(BaseModel):
    symbol: str = "^GSPC"
    history_range: str = "5y"
    generations: int = _config_defaults.max_generations
    days_per_generation: int = _config_defaults.days_per_generation
    ticks_per_day: int = _config_defaults.ticks_per_day
    seed: int | None = 42


class StylizedFactsStats(BaseModel):
    n_days: float
    excess_kurtosis: float | None
    return_autocorr_lag1: float | None
    vol_clustering_lag1: float | None
    annualized_volatility: float | None


class StylizedFactsResponse(BaseModel):
    simulation: StylizedFactsStats
    real: StylizedFactsStats | None
    real_symbol: str
    real_error: str | None = None
    labels: dict[str, str]


class CalibrationResponse(BaseModel):
    symbol: str
    history_range: str
    daily_volatility: float
    fundamental_volatility: float
