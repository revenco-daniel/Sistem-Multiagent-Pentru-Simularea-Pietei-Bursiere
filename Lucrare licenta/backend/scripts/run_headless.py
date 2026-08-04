#!/usr/bin/env python
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.simulation.config import SimulationConfig
from app.simulation.orchestrator import SimulationOrchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the stock market MAS+GA simulation headlessly.")
    parser.add_argument("--generations", type=int, default=5)
    parser.add_argument("--days-per-generation", type=int, default=10)
    parser.add_argument("--ticks-per-day", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--retail", type=int, default=40)
    parser.add_argument("--institutional", type=int, default=8)
    parser.add_argument("--broker-dealer", type=int, default=4)
    parser.add_argument("--market-maker", type=int, default=4)
    args = parser.parse_args()

    config = SimulationConfig(
        agent_counts={
            "retail_investor": args.retail,
            "institutional_investor": args.institutional,
            "broker_dealer": args.broker_dealer,
            "market_maker": args.market_maker,
        },
        ticks_per_day=args.ticks_per_day,
        days_per_generation=args.days_per_generation,
        max_generations=args.generations,
        random_seed=args.seed,
    )

    orchestrator = SimulationOrchestrator(config)

    print(f"Starting simulation: {sum(config.agent_counts.values())} agents, "
          f"{args.generations} generations x {args.days_per_generation} days x {args.ticks_per_day} ticks/day, seed={args.seed}")
    print(f"Initial fundamental value: {config.fundamental_initial_value}")
    print("-" * 100)

    for _ in range(args.generations):
        event = orchestrator.run_generation()
        print(f"Generation {event['generation']:>3} | price={orchestrator._last_mark_price:>10.2f} "
              f"| fundamental={orchestrator.fundamental.value:>8.2f}")
        for archetype, stats in event["fitness_stats"].items():
            print(f"    {archetype:<24} mean={stats['mean']:>8.4f}  best={stats['best']:>8.4f}  worst={stats['worst']:>8.4f}")
        print("-" * 100)

    print("Done.")


if __name__ == "__main__":
    main()
