#!/usr/bin/env python
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.analysis.stylized_facts import LABELS, fetch_real_daily_closes, run_simulation_daily_closes, stylized_facts
from app.simulation.config import SimulationConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare simulated vs. real stylized facts of return distributions.")
    parser.add_argument("--symbol", default="^GSPC", help="Yahoo Finance ticker for the real reference series")
    parser.add_argument("--range", default="5y", dest="range_", help="History range (e.g. 1y, 5y, 10y)")
    parser.add_argument("--generations", type=int, default=15)
    parser.add_argument("--days-per-generation", type=int, default=20)
    parser.add_argument("--ticks-per-day", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print(f"Fetching real reference data: {args.symbol} ({args.range_})...")
    real_stats = None
    try:
        real_prices = fetch_real_daily_closes(args.symbol, args.range_)
        real_stats = stylized_facts(real_prices)
    except Exception as exc:
        print(f"  Could not fetch real data ({exc}); showing simulation-only stats.")

    print("Running simulation...")
    config = SimulationConfig(
        max_generations=args.generations,
        days_per_generation=args.days_per_generation,
        ticks_per_day=args.ticks_per_day,
        random_seed=args.seed,
    )
    sim_prices = run_simulation_daily_closes(config)
    sim_stats = stylized_facts(sim_prices)

    header = f"{'Statistica':<58}{'Simulare':>12}"
    if real_stats:
        header += f"{args.symbol:>14}"
    print("\n" + "=" * len(header))
    print(header)
    print("=" * len(header))
    for key, label in LABELS.items():
        line = f"{label:<58}{sim_stats[key]:>12.4f}"
        if real_stats:
            line += f"{real_stats[key]:>14.4f}"
        print(line)
    print("=" * len(header))
    print(
        "\nNota: aceasta e o comparatie CALITATIVA a regularitatilor statistice documentate in\n"
        "literatura (stylized facts), nu o calibrare cantitativa a simularii fata de piata reala."
    )


if __name__ == "__main__":
    main()
