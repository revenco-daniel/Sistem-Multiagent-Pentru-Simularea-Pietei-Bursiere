from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.api.routes_control import get_service
from app.api.schemas import HistoryResponse

router = APIRouter(prefix="/api", tags=["history"])


@router.get("/simulations/{sim_id}/history", response_model=HistoryResponse)
def get_history(sim_id: str, since_tick: int = 0) -> HistoryResponse:
    run = get_service().get(sim_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation not found")
    ticks = [t for t in run.tick_buffer if t["tick"] >= since_tick]
    return HistoryResponse(ticks=ticks, generations=run.generation_buffer)
