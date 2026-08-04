import time

from fastapi.testclient import TestClient

from app.main import app

FAST_CONFIG = {
    "agent_counts": {"retail_investor": 5, "institutional_investor": 2, "broker_dealer": 1, "market_maker": 1},
    "ticks_per_day": 5,
    "days_per_generation": 2,
    "max_generations": 3,
}


def test_start_after_reset_succeeds_while_previous_run_was_active():
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": FAST_CONFIG}).json()["simulation_id"]

        start_resp = client.post(f"/api/simulations/{sim_id}/start")
        assert start_resp.status_code == 200

        time.sleep(0.2)

        reset_resp = client.post(f"/api/simulations/{sim_id}/reset")
        assert reset_resp.status_code == 200

        status_after_reset = client.get(f"/api/simulations/{sim_id}/status").json()
        assert status_after_reset["tick"] == 0
        assert status_after_reset["day"] == 0

        restart_resp = client.post(f"/api/simulations/{sim_id}/start")
        assert restart_resp.status_code == 200
        assert restart_resp.json()["status"] == "started"


def test_reset_while_paused_also_allows_restart():
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": FAST_CONFIG}).json()["simulation_id"]
        client.post(f"/api/simulations/{sim_id}/start")
        time.sleep(0.2)
        client.post(f"/api/simulations/{sim_id}/pause")
        time.sleep(0.1)

        reset_resp = client.post(f"/api/simulations/{sim_id}/reset")
        assert reset_resp.status_code == 200

        restart_resp = client.post(f"/api/simulations/{sim_id}/start")
        assert restart_resp.status_code == 200


def test_fast_forward_completes_the_run_much_sooner_than_normal_pacing():
    slow_config = {**FAST_CONFIG, "ticks_per_day": 20, "days_per_generation": 5, "max_generations": 2}
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": slow_config}).json()["simulation_id"]
        client.post(f"/api/simulations/{sim_id}/start")

        resp = client.post(f"/api/simulations/{sim_id}/fast-forward")
        assert resp.status_code == 200

        deadline = time.time() + 5
        status = client.get(f"/api/simulations/{sim_id}/status").json()["status"]
        while status != "completed" and time.time() < deadline:
            time.sleep(0.1)
            status = client.get(f"/api/simulations/{sim_id}/status").json()["status"]

        assert status == "completed"


def test_reset_actually_stops_old_ticks_from_continuing_to_stream():
    with TestClient(app) as client:
        sim_id = client.post("/api/simulations", json={"config": FAST_CONFIG}).json()["simulation_id"]
        client.post(f"/api/simulations/{sim_id}/start")
        time.sleep(0.3)

        client.post(f"/api/simulations/{sim_id}/reset")
        ticks_right_after_reset = len(client.get(f"/api/simulations/{sim_id}/history").json()["ticks"])
        assert ticks_right_after_reset == 0

        time.sleep(0.3)
        ticks_after_waiting = len(client.get(f"/api/simulations/{sim_id}/history").json()["ticks"])
        assert ticks_after_waiting == 0
