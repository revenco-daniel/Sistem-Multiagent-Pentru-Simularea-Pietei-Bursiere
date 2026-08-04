from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analysis, routes_control, routes_history, ws_stream
from app.api.connection_manager import ConnectionManager
from app.api.service import SimulationService
from app.config import settings

app = FastAPI(title="Adaptive Multi-Agent Stock Market Simulator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

routes_control.init_service(SimulationService(ConnectionManager()))

app.include_router(routes_control.router)
app.include_router(routes_history.router)
app.include_router(routes_analysis.router)
app.include_router(ws_stream.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}
