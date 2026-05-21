"""
Vizualizarea rezultatelor simularii.
Genereaza un tablou de bord cu 6 grafice salvat in PNG.
"""
from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import pandas as pd
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from model import StockMarketModel


def _normal_pdf(x: np.ndarray, mu: float, sigma: float) -> np.ndarray:
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))


def visualize_results(
    model: "StockMarketModel",
    model_df: pd.DataFrame,
    agent_df: pd.DataFrame,
    save_path: str = "simulare_rezultate.png",
) -> None:
    fig = plt.figure(figsize=(18, 12))
    fig.suptitle(
        "Simulare Piata Bursiera — Sistem Multi-Agent",
        fontsize=15,
        fontweight="bold",
        y=0.98,
    )

    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.35)

    # ------------------------------------------------------------------
    # 1. Pret piata vs. valoare fundamentala (ocupa toata prima linie)
    # ------------------------------------------------------------------
    ax1 = fig.add_subplot(gs[0, :])
    steps = model_df.index
    ax1.plot(steps, model_df["price"], color="#1565C0", linewidth=1.4, label="Pret piata")
    ax1.plot(steps, model_df["fundamental"], color="#C62828", linewidth=1.2,
             linestyle="--", label="Valoare fundamentala")
    ax1.fill_between(steps, model_df["price"], model_df["fundamental"],
                     alpha=0.12, color="#7B1FA2")
    ax1.set_title("Evolutia Pretului fata de Valoarea Fundamentala", fontsize=11)
    ax1.set_xlabel("Pas de simulare")
    ax1.set_ylabel("Pret ($)")
    ax1.legend(loc="upper left")
    ax1.grid(True, alpha=0.3)

    # ------------------------------------------------------------------
    # 2. Volum tranzactionat
    # ------------------------------------------------------------------
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.bar(steps, model_df["volume"], color="#388E3C", alpha=0.7, width=1.0)
    ax2.set_title("Volum Tranzactionat", fontsize=10)
    ax2.set_xlabel("Pas")
    ax2.set_ylabel("Actiuni")
    ax2.grid(True, alpha=0.3, axis="y")

    # ------------------------------------------------------------------
    # 3. Bid-Ask Spread
    # ------------------------------------------------------------------
    ax3 = fig.add_subplot(gs[1, 1])
    ax3.plot(steps, model_df["spread"], color="#EF6C00", linewidth=1.2)
    ax3.set_title("Bid-Ask Spread", fontsize=10)
    ax3.set_xlabel("Pas")
    ax3.set_ylabel("Spread ($)")
    ax3.grid(True, alpha=0.3)

    # ------------------------------------------------------------------
    # 4. Averea totala a pietei
    # ------------------------------------------------------------------
    ax4 = fig.add_subplot(gs[1, 2])
    ax4.plot(steps, model_df["total_wealth"] / 1e6, color="#6A1B9A", linewidth=1.4)
    ax4.set_title("Avere Totala (milioane $)", fontsize=10)
    ax4.set_xlabel("Pas")
    ax4.set_ylabel("Mil. $")
    ax4.grid(True, alpha=0.3)

    # ------------------------------------------------------------------
    # 5. Averea medie per tip agent
    # ------------------------------------------------------------------
    ax5 = fig.add_subplot(gs[2, 0:2])

    type_colors = {
        "FundamentalTrader": "#1976D2",
        "TechnicalTrader": "#388E3C",
        "MarketMaker": "#F57C00",
        "NoiseTrader": "#D32F2F",
    }
    type_labels_ro = {
        "FundamentalTrader": "Trader Fundamental",
        "TechnicalTrader": "Trader Tehnic",
        "MarketMaker": "Market Maker",
        "NoiseTrader": "Noise Trader",
    }

    for atype, color in type_colors.items():
        group_df = agent_df[agent_df["type"] == atype]
        if group_df.empty:
            continue
        avg_wealth = group_df.groupby("step")["wealth"].mean()
        label = type_labels_ro.get(atype, atype)
        ax5.plot(avg_wealth.index, avg_wealth.values, color=color,
                 linewidth=1.4, label=label)

    ax5.set_title("Avere Medie pe Tip de Agent", fontsize=10)
    ax5.set_xlabel("Pas")
    ax5.set_ylabel("Avere ($)")
    ax5.legend(fontsize=8)
    ax5.grid(True, alpha=0.3)

    # ------------------------------------------------------------------
    # 6. Distributia randamentelor
    # ------------------------------------------------------------------
    ax6 = fig.add_subplot(gs[2, 2])
    rets = np.array(model.stock.returns())
    if len(rets) > 10:
        ax6.hist(rets, bins=60, color="#5C6BC0", alpha=0.75, density=True)
        mu, sigma = float(np.mean(rets)), float(np.std(rets))
        if sigma > 0:
            x = np.linspace(rets.min(), rets.max(), 200)
            ax6.plot(x, _normal_pdf(x, mu, sigma), "r-", linewidth=1.4,
                     label=f"Normal\nμ={mu:.5f}\nσ={sigma:.5f}")
            ax6.legend(fontsize=7)
    ax6.set_title("Distributia Randamentelor", fontsize=10)
    ax6.set_xlabel("Randament")
    ax6.set_ylabel("Densitate")
    ax6.grid(True, alpha=0.3)

    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    print(f"\nGrafice salvate in '{save_path}'")
    plt.show()
