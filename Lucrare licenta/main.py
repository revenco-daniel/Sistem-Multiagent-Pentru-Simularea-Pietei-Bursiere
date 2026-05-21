"""
Simulare Piata Bursiera - Sistem Multi-Agent
============================================
Punct de intrare principal.

Utilizare:
  python main.py
  python main.py --steps 1000 --seed 123
  python main.py --steps 500 --fundamental 15 --technical 10 --market-maker 5 --noise 20
  python main.py --no-plot   (ruleaza fara grafice)
"""
import argparse
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulare Piata Bursiera - Sistem Multi-Agent",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--steps", type=int, default=500,
                        help="Numarul de pasi de simulare")
    parser.add_argument("--fundamental", type=int, default=10,
                        help="Numar traderi fundamentali")
    parser.add_argument("--technical", type=int, default=10,
                        help="Numar traderi tehnici (chartisti)")
    parser.add_argument("--market-maker", type=int, default=3,
                        help="Numar market makers")
    parser.add_argument("--noise", type=int, default=15,
                        help="Numar noise traders")
    parser.add_argument("--initial-price", type=float, default=100.0,
                        help="Pretul initial al actiunii")
    parser.add_argument("--initial-cash", type=float, default=10_000.0,
                        help="Cash initial per agent ($)")
    parser.add_argument("--initial-shares", type=int, default=100,
                        help="Actiuni initiale per agent")
    parser.add_argument("--seed", type=int, default=42,
                        help="Seed pentru reproducibilitate")
    parser.add_argument("--no-plot", action="store_true",
                        help="Dezactiveaza generarea graficelor")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("=" * 60)
    print("  SIMULARE PIATA BURSIERA — SISTEM MULTI-AGENT")
    print("=" * 60)
    print(f"\n  Configuratie:")
    print(f"    Pasi simulare       : {args.steps}")
    print(f"    Traderi fundamentali: {args.fundamental}")
    print(f"    Traderi tehnici     : {args.technical}")
    print(f"    Market makers       : {args.market_maker}")
    print(f"    Noise traders       : {args.noise}")
    print(f"    Pret initial        : {args.initial_price:.2f} $")
    print(f"    Cash initial/agent  : {args.initial_cash:.0f} $")
    print(f"    Actiuni initiale    : {args.initial_shares}")
    print(f"    Seed aleator        : {args.seed}")

    total_agents = args.fundamental + args.technical + args.market_maker + args.noise
    print(f"\n  Total agenti        : {total_agents}")
    print()

    # Import dupa validarea argumentelor
    from model import StockMarketModel
    from visualization import visualize_results

    model = StockMarketModel(
        n_fundamental=args.fundamental,
        n_technical=args.technical,
        n_market_maker=args.market_maker,
        n_noise=args.noise,
        initial_price=args.initial_price,
        initial_cash=args.initial_cash,
        initial_shares=args.initial_shares,
        seed=args.seed,
    )

    print("  Rulare simulare...")
    print("-" * 60)
    model.run(steps=args.steps)
    print("-" * 60)

    model.print_summary()

    if not args.no_plot:
        print("\n  Generare grafice...")
        model_df = model.get_model_dataframe()
        agent_df = model.get_agent_dataframe()
        visualize_results(model, model_df, agent_df)
    else:
        print("\n  Graficele au fost dezactivate (--no-plot).")


if __name__ == "__main__":
    main()
