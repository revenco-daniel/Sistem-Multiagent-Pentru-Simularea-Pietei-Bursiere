from __future__ import annotations

from app.analysis.market_calibration import calibrate_fundamental_volatility
from app.analysis.stylized_facts import (
    LABELS,
    extract_daily_closes_from_ticks,
    fetch_real_daily_closes,
    run_simulation_daily_closes,
    stylized_facts,
)
from app.api.routes_control import get_service
from app.api.schemas import CalibrationResponse, StylizedFactsRequest, StylizedFactsResponse
from app.simulation.config import SimulationConfig
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analysis/stylized-facts", response_model=StylizedFactsResponse)
def analyze_stylized_facts(request: StylizedFactsRequest) -> StylizedFactsResponse:
    """Runs a fresh headless simulation and compares its return-distribution statistics against a
    real reference index fetched live from Yahoo Finance. Sync route (not async def): both the
    simulation and the network fetch are blocking, and FastAPI runs sync routes in a thread pool,
    so this doesn't block the event loop (and therefore doesn't stall other running simulations'
    WebSocket broadcasts)."""
    real_stats = None
    real_error = None
    try:
        real_prices = fetch_real_daily_closes(request.symbol, request.history_range)
        real_stats = stylized_facts(real_prices)
    except Exception as exc:
        real_error = str(exc)

    config = SimulationConfig(
        max_generations=request.generations,
        days_per_generation=request.days_per_generation,
        ticks_per_day=request.ticks_per_day,
        random_seed=request.seed,
    )
    sim_prices = run_simulation_daily_closes(config)
    sim_stats = stylized_facts(sim_prices)

    return StylizedFactsResponse(
        simulation=sim_stats,
        real=real_stats,
        real_symbol=request.symbol,
        real_error=real_error,
        labels=LABELS,
    )


@router.get("/simulations/{sim_id}/stylized-facts", response_model=StylizedFactsResponse)
def simulation_stylized_facts(sim_id: str, symbol: str = "^GSPC", history_range: str = "5y") -> StylizedFactsResponse:
    """Computes stylized-facts statistics directly from a simulation run's own buffered tick
    history (no new simulation is run) and compares them against a real reference index. This is
    what the frontend calls automatically once a run reaches "completed", so the comparison
    reflects the exact run the user just watched rather than an unrelated stand-alone one."""
    run = get_service().get(sim_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation not found")

    daily_closes = extract_daily_closes_from_ticks(run.tick_buffer)
    if len(daily_closes) < 3:
        raise HTTPException(status_code=400, detail="Not enough simulated days yet to compute statistics")
    sim_stats = stylized_facts(daily_closes)

    real_stats = None
    real_error = None
    try:
        real_prices = fetch_real_daily_closes(symbol, history_range)
        real_stats = stylized_facts(real_prices)
    except Exception as exc:
        real_error = str(exc)

    return StylizedFactsResponse(
        simulation=sim_stats,
        real=real_stats,
        real_symbol=symbol,
        real_error=real_error,
        labels=LABELS,
    )


@router.get("/analysis/calibration", response_model=CalibrationResponse)
def calibration(
    symbol: str = "^GSPC",
    history_range: str = "3mo",
    fundamental_initial_value: float = 100.0,
    ticks_per_day: int = 50,
) -> CalibrationResponse:
    """Reads real, current market volatility and converts it into a `fundamental_volatility`
    value appropriate for this simulation's price scale and tick cadence — lets a run be
    calibrated to the actual current volatility regime instead of an arbitrary constant."""
    try:
        result = calibrate_fundamental_volatility(symbol, history_range, fundamental_initial_value, ticks_per_day)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not fetch/calibrate from real market data: {exc}")
    return CalibrationResponse(**result)
