from fastapi.testclient import TestClient

from app.analysis.market_calibration import calibrate_fundamental_volatility
from app.main import app


def test_calibrate_fundamental_volatility_returns_positive_scaled_value():
    result = calibrate_fundamental_volatility("^GSPC", "3mo", fundamental_initial_value=100.0, ticks_per_day=50)
    assert result["daily_volatility"] > 0
    assert result["fundamental_volatility"] > 0
    assert result["fundamental_volatility"] < result["daily_volatility"] * 100.0


def test_calibrate_fundamental_volatility_scales_down_with_more_ticks_per_day():
    coarse = calibrate_fundamental_volatility("^GSPC", "3mo", 100.0, ticks_per_day=10)
    fine = calibrate_fundamental_volatility("^GSPC", "3mo", 100.0, ticks_per_day=200)
    assert fine["fundamental_volatility"] < coarse["fundamental_volatility"]


def test_calibration_api_endpoint():
    with TestClient(app) as client:
        resp = client.get("/api/analysis/calibration", params={"symbol": "^GSPC", "history_range": "3mo"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["fundamental_volatility"] > 0
        assert body["symbol"] == "^GSPC"
