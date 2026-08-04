from __future__ import annotations

import numpy as np

from app.analysis.stylized_facts import fetch_real_daily_closes


def estimate_recent_daily_volatility(symbol: str, range_: str = "3mo") -> float:
    closes = fetch_real_daily_closes(symbol, range_)
    if len(closes) < 3:
        raise ValueError(f"Not enough real data points for {symbol}/{range_} to estimate volatility")
    returns = np.diff(closes) / closes[:-1]
    return float(returns.std())


def calibrate_fundamental_volatility(
    symbol: str, range_: str, fundamental_initial_value: float, ticks_per_day: int
) -> dict:
    daily_vol = estimate_recent_daily_volatility(symbol, range_)
    per_tick_return_vol = daily_vol / (ticks_per_day**0.5)
    per_tick_absolute_vol = per_tick_return_vol * fundamental_initial_value
    return {
        "symbol": symbol,
        "history_range": range_,
        "daily_volatility": daily_vol,
        "fundamental_volatility": round(per_tick_absolute_vol, 4),
    }
