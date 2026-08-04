import time

from fastapi.testclient import TestClient

from app.main import app

FAST_CONFIG = {
    "agent_counts": {"retail_investor": 5, "institutional_investor": 2, "broker_dealer": 1, "market_maker": 1},
    "ticks_per_day": 5,
    "days_per_generation": 2,
    "max_generations": 2,
}


def test_simulation_stylized_facts_uses_the_runs_own_data():
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": FAST_CONFIG}).json()["simulation_id"]
        client.post(f"/api/simulations/{sim_id}/start")
        time.sleep(1.5)

        resp = client.get(f"/api/simulations/{sim_id}/stylized-facts")
        assert resp.status_code == 200
        body = resp.json()
        assert body["simulation"]["n_days"] >= 3
        assert "excess_kurtosis" in body["simulation"]
        assert body["real_symbol"] == "^GSPC"


def test_simulation_stylized_facts_404_for_unknown_simulation():
    with TestClient(app) as client:
        resp = client.get("/api/simulations/does-not-exist/stylized-facts")
        assert resp.status_code == 404


def test_simulation_stylized_facts_400_when_too_few_days_simulated():
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": FAST_CONFIG}).json()["simulation_id"]
        resp = client.get(f"/api/simulations/{sim_id}/stylized-facts")
        assert resp.status_code == 400
