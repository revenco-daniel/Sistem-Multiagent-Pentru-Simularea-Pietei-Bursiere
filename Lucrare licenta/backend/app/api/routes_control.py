from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.agents.factory import ARCHETYPES
from app.api.schemas import CreateSimulationRequest, CreateSimulationResponse, SimulationStatusResponse
from app.api.service import SimulationService
from app.simulation.config import SimulationConfig

router = APIRouter(prefix="/api", tags=["control"])

_service: SimulationService | None = None


def get_service() -> SimulationService:
    if _service is None:
        raise RuntimeError("SimulationService not initialized")
    return _service


def init_service(service: SimulationService) -> None:
    global _service
    _service = service


@router.get("/config/defaults", response_model=SimulationConfig)
def config_defaults() -> SimulationConfig:
    return SimulationConfig()


@router.get("/config/genome-spec")
def genome_spec() -> dict[str, list[dict[str, float | str]]]:
    """Exposes each archetype's gene bounds (name/low/high) so the frontend can normalize a gene's
    evolved mean into a 0-100% "where in its allowed range" figure without duplicating these bounds
    by hand — they live in one place (each Agent subclass's genome_spec)."""
    return {
        archetype: [{"name": spec.name, "low": spec.low, "high": spec.high} for spec in agent_cls.genome_spec]
        for archetype, agent_cls in ARCHETYPES.items()
    }


@router.post("/simulations", response_model=CreateSimulationResponse)
def create_simulation(request: CreateSimulationRequest) -> CreateSimulationResponse:
    sim_id = get_service().create(request.config)
    return CreateSimulationResponse(simulation_id=sim_id)


@router.post("/simulations/{sim_id}/start")
async def start_simulation(sim_id: str) -> dict:
    if not get_service().start(sim_id):
        raise HTTPException(status_code=404, detail="Simulation not found or already running")
    return {"status": "started"}


@router.post("/simulations/{sim_id}/pause")
def pause_simulation(sim_id: str) -> dict:
    if not get_service().pause(sim_id):
        raise HTTPException(status_code=404, detail="Simulation not found")
    return {"status": "paused"}


@router.post("/simulations/{sim_id}/resume")
def resume_simulation(sim_id: str) -> dict:
    if not get_service().resume(sim_id):
        raise HTTPException(status_code=404, detail="Simulation not found")
    return {"status": "resumed"}


@router.post("/simulations/{sim_id}/fast-forward")
def fast_forward_simulation(sim_id: str) -> dict:
    result = get_service().fast_forward(sim_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return {"status": "fast-forwarding" if result["fast_forwarded"] else "normal-speed", **result}


@router.post("/simulations/{sim_id}/reset")
async def reset_simulation(sim_id: str) -> dict:
    if not await get_service().reset(sim_id):
        raise HTTPException(status_code=404, detail="Simulation not found")
    return {"status": "reset"}


@router.get("/simulations/{sim_id}/status", response_model=SimulationStatusResponse)
def simulation_status(sim_id: str) -> SimulationStatusResponse:
    run = get_service().get(sim_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation not found")
    orch = run.orchestrator
    return SimulationStatusResponse(
        simulation_id=sim_id, status=orch.status, tick=orch.tick, day=orch.day, generation=orch.generation
    )
