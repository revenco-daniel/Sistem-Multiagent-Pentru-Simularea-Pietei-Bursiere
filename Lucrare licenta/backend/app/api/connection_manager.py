from __future__ import annotations

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = {}

    async def connect(self, sim_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(sim_id, []).append(websocket)

    def disconnect(self, sim_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(sim_id)
        if conns and websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, sim_id: str, message: dict) -> None:
        conns = list(self._connections.get(sim_id, []))
        stale: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(sim_id, ws)
