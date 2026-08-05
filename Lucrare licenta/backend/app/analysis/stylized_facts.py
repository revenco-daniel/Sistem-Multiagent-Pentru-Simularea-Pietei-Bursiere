from __future__ import annotations

import json
import urllib.request

import numpy as np

from app.simulation.config import SimulationConfig
from app.simulation.orchestrator import SimulationOrchestrator

LABELS = {
    "n_days": "Număr de zile",
    "excess_kurtosis": "Coeficient de boltire (real: > 0)",
    "return_autocorr_lag1": "Predictibilitate randamente (real: ~ 0)",
    "vol_clustering_lag1": "Aglomerare volatilitate (real: > 0)",
    "annualized_volatility": "Volatilitate anualizată",
}


def fetch_real_daily_closes(symbol: str, range_: str) -> np.ndarray:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={range_}&interval=1d"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)
    result = data["chart"]["result"][0]
    closes = result["indicators"]["quote"][0]["close"]
    return np.array([c for c in closes if c is not None], dtype=float)


def extract_daily_closes_from_ticks(ticks: list[dict]) -> np.ndarray:
    closes_by_day: dict[int, float] = {}
    for tick in ticks:
        closes_by_day[tick["day"]] = tick["price"]
    return np.array([closes_by_day[day] for day in sorted(closes_by_day)], dtype=float)


def run_simulation_daily_closes(config: SimulationConfig) -> np.ndarray:
    orchestrator = SimulationOrchestrator(config)
    daily_closes = []
    for _ in range(config.max_generations):
        for _ in range(config.days_per_generation):
            orchestrator.step_day()
            daily_closes.append(orchestrator._last_mark_price)
        orchestrator.finish_generation()
    return np.array(daily_closes, dtype=float)


def stylized_facts(prices: np.ndarray) -> dict:
    returns = np.diff(prices) / prices[:-1]
    std = returns.std()
    excess_kurtosis = float(np.mean(((returns - returns.mean()) / std) ** 4) - 3) if std > 0 else float("nan")
    return_autocorr_lag1 = float(np.corrcoef(returns[:-1], returns[1:])[0, 1]) if len(returns) > 2 else float("nan")
    abs_returns = np.abs(returns)
    vol_clustering_lag1 = float(np.corrcoef(abs_returns[:-1], abs_returns[1:])[0, 1]) if len(returns) > 2 else float("nan")
    annualized_vol = float(std * np.sqrt(252))
    return {
        "n_days": len(prices),
        "excess_kurtosis": excess_kurtosis,
        "return_autocorr_lag1": return_autocorr_lag1,
        "vol_clustering_lag1": vol_clustering_lag1,
        "annualized_volatility": annualized_vol,
    }
