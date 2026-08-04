from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field

from app.api.connection_manager import ConnectionManager
from app.simulation.config import SimulationConfig
from app.simulation.orchestrator import SimulationOrchestrator


@dataclass
class SimulationRun:
    id: str
    orchestrator: SimulationOrchestrator
    tick_buffer: list[dict] = field(default_factory=list)
    generation_buffer: list[dict] = field(default_factory=list)
    task: asyncio.Task | None = None
    paused: bool = False
    stop_requested: bool = False
    tick_delay: float = 0.05
    normal_tick_delay: float = 0.05
    fast_forwarded: bool = False
    max_buffered_ticks: int = 5000


class SimulationService:
    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager
        self._runs: dict[str, SimulationRun] = {}

    def create(self, config: SimulationConfig) -> str:
        sim_id = str(uuid.uuid4())
        orchestrator = SimulationOrchestrator(config)
        max_buffered_ticks = config.max_generations * config.days_per_generation * config.ticks_per_day
        run = SimulationRun(id=sim_id, orchestrator=orchestrator, max_buffered_ticks=max_buffered_ticks)
        self._runs[sim_id] = run
        return sim_id

    def get(self, sim_id: str) -> SimulationRun | None:
        return self._runs.get(sim_id)

    def start(self, sim_id: str) -> bool:
        run = self._runs.get(sim_id)
        if run is None or (run.task is not None and not run.task.done()):
            return False
        run.stop_requested = False
        run.paused = False
        run.task = asyncio.create_task(self._run_loop(run))
        return True

    def pause(self, sim_id: str) -> bool:
        run = self._runs.get(sim_id)
        if run is None:
            return False
        run.paused = True
        run.orchestrator.status = "paused"
        return True

    def resume(self, sim_id: str) -> bool:
        run = self._runs.get(sim_id)
        if run is None:
            return False
        run.paused = False
        run.orchestrator.status = "running"
        return True

    def fast_forward(self, sim_id: str) -> dict | None:
        run = self._runs.get(sim_id)
        if run is None:
            return None
        run.fast_forwarded = not run.fast_forwarded
        run.tick_delay = 0.0 if run.fast_forwarded else run.normal_tick_delay
        run.paused = False
        return {"fast_forwarded": run.fast_forwarded}

    async def reset(self, sim_id: str, config: SimulationConfig | None = None) -> bool:
        run = self._runs.get(sim_id)
        if run is None:
            return False

        if run.task is not None and not run.task.done():
            run.paused = False
            run.task.cancel()
            try:
                await run.task
            except asyncio.CancelledError:
                pass

        cfg = config or run.orchestrator.config
        run.orchestrator = SimulationOrchestrator(cfg)
        run.tick_buffer.clear()
        run.generation_buffer.clear()
        run.paused = False
        run.stop_requested = False
        run.task = None
        run.tick_delay = run.normal_tick_delay
        run.fast_forwarded = False
        return True

    async def _run_loop(self, run: SimulationRun) -> None:
        orch = run.orchestrator
        orch.status = "running"
        await self.connection_manager.broadcast(run.id, {"type": "status", "status": "running"})
        try:
            for _ in range(orch.config.max_generations):
                for _ in range(orch.config.days_per_generation):
                    for _ in range(orch.config.ticks_per_day):
                        if run.stop_requested:
                            orch.status = "idle"
                            return
                        while run.paused and not run.stop_requested:
                            await asyncio.sleep(0.1)
                        if run.stop_requested:
                            orch.status = "idle"
                            return
                        tick_event = orch.step_tick()
                        run.tick_buffer.append(tick_event)
                        if len(run.tick_buffer) > run.max_buffered_ticks:
                            run.tick_buffer.pop(0)
                        await self.connection_manager.broadcast(run.id, tick_event)
                        await asyncio.sleep(run.tick_delay)
                    orch.day += 1
                generation_event = orch.finish_generation()
                run.generation_buffer.append(generation_event)
                await self.connection_manager.broadcast(run.id, generation_event)
            orch.status = "completed"
            await self.connection_manager.broadcast(run.id, {"type": "status", "status": "completed"})
        except Exception as exc:
            orch.status = "error"
            await self.connection_manager.broadcast(run.id, {"type": "status", "status": "error", "message": str(exc)})
            raise
