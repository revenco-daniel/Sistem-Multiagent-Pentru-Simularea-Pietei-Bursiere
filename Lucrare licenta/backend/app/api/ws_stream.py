from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.routes_control import get_service

router = APIRouter()


@router.websocket("/ws/simulations/{sim_id}")
async def simulation_ws(websocket: WebSocket, sim_id: str) -> None:
    service = get_service()
    run = service.get(sim_id)
    if run is None:
        await websocket.close(code=4404)
        return

    await service.connection_manager.connect(sim_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        service.connection_manager.disconnect(sim_id, websocket)
