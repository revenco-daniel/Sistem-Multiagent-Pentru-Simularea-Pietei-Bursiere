#!/usr/bin/env python
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.simulation.config import SimulationConfig
from app.simulation.orchestrator import SimulationOrchestrator


def run_and_collect(config: SimulationConfig) -> tuple[list[float], list[float], list[float], list[float]]:
    orchestrator = SimulationOrchestrator(config)
    bubble_magnitudes: list[float] = []
    institutional_mean: list[float] = []
    institutional_best: list[float] = []
    institutional_worst: list[float] = []

    for _ in range(config.max_generations):
        max_deviation = 0.0
        for _ in range(config.days_per_generation):
            for _ in range(config.ticks_per_day):
                orchestrator.step_tick()
                fundamental = orchestrator.fundamental.value
                price = orchestrator._last_mark_price
                if fundamental > 0:
                    max_deviation = max(max_deviation, abs(price / fundamental - 1.0))
            orchestrator.day += 1
        generation_event = orchestrator.finish_generation()
        stats = generation_event["fitness_stats"]["institutional_investor"]
        bubble_magnitudes.append(max_deviation)
        institutional_mean.append(stats["mean"])
        institutional_best.append(stats["best"])
        institutional_worst.append(stats["worst"])

    return bubble_magnitudes, institutional_mean, institutional_best, institutional_worst


def safe_corr(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Test the alpha-decay hypothesis for institutional investors.")
    parser.add_argument("--generations", type=int, default=20)
    parser.add_argument("--days-per-generation", type=int, default=20)
    parser.add_argument("--ticks-per-day", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    config = SimulationConfig(
        max_generations=args.generations,
        days_per_generation=args.days_per_generation,
        ticks_per_day=args.ticks_per_day,
        random_seed=args.seed,
    )

    print(
        f"Rulare: {args.generations} generatii x {args.days_per_generation} zile x {args.ticks_per_day} "
        f"tick-uri, seed={args.seed}, benzi de pret: price_band={config.price_band_pct}, "
        f"fundamental_band={config.fundamental_band_pct}"
    )
    bubble_magnitudes, inst_mean, inst_best, inst_worst = run_and_collect(config)

    print(f"\n{'Gen':>4}  {'Bula (%)':>9}  {'Fitness mediu (%)':>18}  {'Best (%)':>9}  {'Worst (%)':>10}  {'Spread (%)':>11}")
    for i, (bubble, mean, best, worst) in enumerate(zip(bubble_magnitudes, inst_mean, inst_best, inst_worst), start=1):
        spread = best - worst
        print(f"{i:>4}  {bubble * 100:>8.2f}  {mean * 100:>17.2f}  {best * 100:>8.2f}  {worst * 100:>9.2f}  {spread * 100:>10.2f}")

    bubble_arr = np.array(bubble_magnitudes)
    mean_arr = np.array(inst_mean)
    spread_arr = np.array(inst_best) - np.array(inst_worst)
    gen_arr = np.arange(1, len(bubble_arr) + 1, dtype=float)

    same_gen_corr = safe_corr(bubble_arr, mean_arr)
    bubble_trend_corr = safe_corr(gen_arr, bubble_arr)
    fitness_trend_corr = safe_corr(gen_arr, mean_arr)
    spread_trend_corr = safe_corr(gen_arr, spread_arr)

    print("\n" + "=" * 78)
    print(f"Corelatie bula <-> fitness mediu (aceeasi generatie):          {same_gen_corr:>7.3f}")
    print(f"Corelatie generatie <-> amplitudinea bulei (trend in timp):    {bubble_trend_corr:>7.3f}")
    print(f"Corelatie generatie <-> fitness mediu (trend in timp):         {fitness_trend_corr:>7.3f}")
    print(f"Corelatie generatie <-> spread best-worst (trend in timp):     {spread_trend_corr:>7.3f}")
    print("=" * 78)
    print(
        "\nIpoteza A ('self-erosion', bule mai mici in timp): sustinuta doar daca bubble_trend_corr\n"
        "e puternic negativ. Daca amplitudinea bulei ramane aproape constanta (adesea saturata la\n"
        "limita benzii de pret), ipoteza A NU e sustinuta -- oportunitatea de piata nu scade.\n\n"
        "Ipoteza B ('pierdere de diversitate prin convergenta GA'): sustinuta daca fitness-ul mediu\n"
        "scade in timp (fitness_trend_corr negativ) IN CIUDA bulei constante, SI spread-ul\n"
        "best-worst scade si el (spread_trend_corr negativ) -- semn ca populatia se omogenizeaza\n"
        "in jurul unor parametri mai putin extremi, pierzand outlierii norocosi din generatiile\n"
        "initiale (genomuri aleatorii), nu pentru ca piata devine mai eficienta."
    )


if __name__ == "__main__":
    main()
