"""
Modelul principal al simularii pietei bursiere.
Orchestreaza agentii, registrul de ordine si colectarea datelor.

Flux la fiecare pas:
  1. Actualizeaza valoarea fundamentala a actiunii.
  2. Sterge ordinele nesatisfacute din pasul anterior.
  3. Activeaza fiecare agent intr-o ordine aleatoare (agentii submitut ordine).
  4. Potriveste ordinele (call auction).
  5. Executa tranzactiile: actualizeaza portofoliile agentilor.
  6. Actualizeaza pretul pietei (VWAP al tranzactiilor sau mid-price).
  7. Colecteaza date statistice.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from market.order_book import OrderBook, Trade
from market.stock import Stock
from agents.fundamental_trader import FundamentalTrader
from agents.technical_trader import TechnicalTrader
from agents.market_maker import MarketMaker
from agents.noise_trader import NoiseTrader
from agents.base_agent import BaseAgent


class StockMarketModel:
    def __init__(
        self,
        n_fundamental: int = 10,
        n_technical: int = 10,
        n_market_maker: int = 3,
        n_noise: int = 15,
        initial_price: float = 100.0,
        initial_cash: float = 10_000.0,
        initial_shares: int = 100,
        seed: Optional[int] = 42,
    ):
        if seed is not None:
            np.random.seed(seed)
            random.seed(seed)

        # Infrastructura pietei
        self.stock = Stock("SIM", initial_price)
        self.order_book = OrderBook()

        # Agenti
        self.agents: List[BaseAgent] = []
        self._agents_by_id: Dict[int, BaseAgent] = {}

        # Statistici per pas
        self._model_records: List[dict] = []
        self._agent_records: List[dict] = []
        self.step_count: int = 0

        # Crearea agentilor
        agent_id = 0

        for _ in range(n_fundamental):
            a = FundamentalTrader(agent_id, self, initial_cash, initial_shares,
                                  noise_factor=np.random.uniform(0.02, 0.06))
            self._register(a)
            agent_id += 1

        for _ in range(n_technical):
            short_w = np.random.randint(3, 8)
            long_w = np.random.randint(15, 30)
            a = TechnicalTrader(agent_id, self, initial_cash, initial_shares,
                                short_window=short_w, long_window=long_w)
            self._register(a)
            agent_id += 1

        for _ in range(n_market_maker):
            a = MarketMaker(agent_id, self,
                            initial_cash=initial_cash * 3,
                            initial_shares=initial_shares * 3)
            self._register(a)
            agent_id += 1

        for _ in range(n_noise):
            a = NoiseTrader(agent_id, self, initial_cash, initial_shares,
                            trade_prob=np.random.uniform(0.20, 0.45))
            self._register(a)
            agent_id += 1

    # ------------------------------------------------------------------
    # Utilitare interne
    # ------------------------------------------------------------------

    def _register(self, agent: BaseAgent) -> None:
        self.agents.append(agent)
        self._agents_by_id[agent.unique_id] = agent

    def _process_trades(self, trades: List[Trade]) -> None:
        for trade in trades:
            buyer = self._agents_by_id.get(trade.buyer_id)
            seller = self._agents_by_id.get(trade.seller_id)
            if buyer:
                buyer.on_trade("buy", trade.price, trade.quantity)
            if seller:
                seller.on_trade("sell", trade.price, trade.quantity)

    def _vwap(self, trades: List[Trade]) -> float:
        total_val = sum(t.price * t.quantity for t in trades)
        total_qty = sum(t.quantity for t in trades)
        return total_val / total_qty if total_qty > 0 else 0.0

    # ------------------------------------------------------------------
    # Pasul principal al simularii
    # ------------------------------------------------------------------

    def step(self) -> None:
        # 1. Actualizeaza valoarea fundamentala
        self.stock.update_fundamental()

        # 2. Sterge ordinele nesatisfacute
        self.order_book.clear()

        # 3. Activare aleatoare a agentilor
        shuffled = self.agents[:]
        random.shuffle(shuffled)
        for agent in shuffled:
            agent.step()

        # 4. Potrivire ordine (call auction)
        new_trades = self.order_book.match()

        # 5. Executa tranzactiile
        self._process_trades(new_trades)

        # 6. Actualizeaza pretul pietei
        if new_trades:
            new_price = self._vwap(new_trades)
        elif self.order_book.mid_price is not None:
            new_price = self.order_book.mid_price
        else:
            new_price = self.stock.current_price

        volume = sum(t.quantity for t in new_trades)
        self.stock.update_market_price(new_price, volume)

        # 7. Colecteaza date
        self._collect(volume)
        self.step_count += 1

    def run(self, steps: int = 500) -> None:
        for i in range(steps):
            self.step()
            if (i + 1) % 100 == 0:
                print(f"  Pas {i + 1}/{steps} | Pret: {self.stock.current_price:.2f} "
                      f"| Fundamental: {self.stock.fundamental_value:.2f} "
                      f"| Volum: {self.stock.volume_history[-1]}")

    # ------------------------------------------------------------------
    # Colectare date
    # ------------------------------------------------------------------

    def _collect(self, volume: int) -> None:
        self._model_records.append({
            "step": self.step_count,
            "price": self.stock.current_price,
            "fundamental": self.stock.fundamental_value,
            "spread": self.order_book.spread or 0.0,
            "volume": volume,
            "total_wealth": sum(a.wealth for a in self.agents),
            "n_bids": len(self.order_book.bids),
            "n_asks": len(self.order_book.asks),
        })

        for agent in self.agents:
            self._agent_records.append({
                "step": self.step_count,
                "agent_id": agent.unique_id,
                "type": type(agent).__name__,
                "wealth": agent.wealth,
                "cash": agent.cash,
                "shares": agent.shares,
                "trades": agent.trades_executed,
            })

    def get_model_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self._model_records).set_index("step")

    def get_agent_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self._agent_records)

    # ------------------------------------------------------------------
    # Statistici finale
    # ------------------------------------------------------------------

    def print_summary(self) -> None:
        price = self.stock.current_price
        fundamental = self.stock.fundamental_value
        mispricing = (price - fundamental) / fundamental * 100
        vol = self.stock.volatility(50) * 100
        total_trades = len(self.order_book.all_trades)

        print("\n" + "=" * 60)
        print("  STATISTICI FINALE")
        print("=" * 60)
        print(f"  Pret piata final  : {price:.2f}")
        print(f"  Valoare fundamentala: {fundamental:.2f}")
        print(f"  Evaluare gresita  : {mispricing:+.2f}%")
        print(f"  Volatilitate (50p): {vol:.2f}%")
        print(f"  Total tranzactii  : {total_trades}")

        initial_wealth = (
            self.agents[0].wealth_history[0] if self.agents[0].wealth_history
            else 10_000 + 100 * 100.0
        )

        by_type: Dict[str, list] = {}
        for a in self.agents:
            t = type(a).__name__
            by_type.setdefault(t, []).append(a)

        print("\n  Avere medie pe tip agent:")
        for atype, group in by_type.items():
            avg = np.mean([a.wealth for a in group])
            init = np.mean([a.wealth_history[0] for a in group if a.wealth_history])
            pct = (avg - init) / init * 100 if init > 0 else 0
            print(f"    {atype:<22}: {avg:>10.0f} $ ({pct:+.1f}%)")
