export type Archetype = "retail_investor" | "institutional_investor" | "broker_dealer" | "market_maker";

export interface SimulationConfig {
  agent_counts: Record<Archetype, number>;
  initial_cash: Record<Archetype, number>;
  initial_inventory: number;
  ticks_per_day: number;
  days_per_generation: number;
  max_generations: number;
  tournament_size: number;
  crossover_rate: number;
  mutation_rate: number;
  elite_count: number;
  stale_order_max_age: number;
  imbalance_window: number;
  price_band_pct: number;
  fundamental_band_pct: number;
  fundamental_initial_value: number;
  fundamental_mean_reversion: number;
  fundamental_volatility: number;
  random_seed: number | null;
}

export interface DepthSnapshot {
  bids: [number, number][];
  asks: [number, number][];
}

export interface TickEvent {
  type: "tick";
  generation: number;
  day: number;
  tick: number;
  price: number;
  fundamental_value: number;
  best_bid: number | null;
  best_ask: number | null;
  volume: number;
  order_book_snapshot: DepthSnapshot;
  trades: { price: number; quantity: number }[];
}

export interface FitnessStats {
  mean: number;
  best: number;
  worst: number;
}

export interface GenerationEvent {
  type: "generation_end";
  generation: number;
  fitness_stats: Record<Archetype, FitnessStats>;
  genome_summary: Record<Archetype, Record<string, { mean: number; std: number }>>;
  wealth_distribution: Record<Archetype, number[]>;
}

export interface StatusEvent {
  type: "status";
  status: "running" | "paused" | "completed" | "error" | "idle";
  message?: string;
}

export type SimulationEvent = TickEvent | GenerationEvent | StatusEvent;

export interface SimulationStatusResponse {
  simulation_id: string;
  status: string;
  tick: number;
  day: number;
  generation: number;
}

export interface HistoryResponse {
  ticks: TickEvent[];
  generations: GenerationEvent[];
}

export interface StylizedFactsRequest {
  symbol: string;
  history_range: string;
  generations: number;
  days_per_generation: number;
  ticks_per_day: number;
  seed: number | null;
}

export interface StylizedFactsStats {
  n_days: number;
  excess_kurtosis: number | null;
  return_autocorr_lag1: number | null;
  vol_clustering_lag1: number | null;
  annualized_volatility: number | null;
}

export interface StylizedFactsResponse {
  simulation: StylizedFactsStats;
  real: StylizedFactsStats | null;
  real_symbol: string;
  real_error: string | null;
  labels: Record<keyof StylizedFactsStats, string>;
}

export interface CalibrationResponse {
  symbol: string;
  history_range: string;
  daily_volatility: number;
  fundamental_volatility: number;
}

export interface GenomeSpecEntry {
  name: string;
  low: number;
  high: number;
}

export type GenomeSpecResponse = Record<Archetype, GenomeSpecEntry[]>;

export const ARCHETYPES: Archetype[] = ["retail_investor", "institutional_investor", "broker_dealer", "market_maker"];

export const ARCHETYPE_LABELS: Record<Archetype, string> = {
  retail_investor: "Investitor retail",
  institutional_investor: "Investitor instituțional",
  broker_dealer: "Broker/dealer",
  market_maker: "Market maker",
};

export const GENE_LABELS: Record<string, string> = {
  sentiment_sensitivity: "Sensibilitate la sentiment",
  herding_factor: "Factor de conformare (herding)",
  fomo_sensitivity: "Sensibilitate FOMO",
  overreaction_sensitivity: "Sensibilitate la supra-reacție",
  momentum_window: "Fereastră de momentum",
  order_size_mean: "Dimensiune medie ordin",
  risk_aversion: "Aversiune la risc",
  fundamental_weight: "Pondere valoare fundamentală",
  position_limit: "Limită de poziție",
  execution_slices: "Tranșe de execuție",
  rebalance_threshold: "Prag de rebalansare",
  risk_budget: "Buget de risc",
  signal_smoothing_window: "Fereastră de netezire a semnalului",
  spread_markup: "Marjă adăugată la spread",
  inventory_limit: "Limită de inventar",
  internalization_rate: "Rată de internalizare",
  hedge_aggressiveness: "Agresivitate de acoperire (hedging)",
  base_spread: "Spread de bază",
  inventory_skew_sensitivity: "Sensibilitate la dezechilibru de inventar",
  quote_size: "Dimensiune cotație",
  volatility_spread_multiplier: "Multiplicator spread-volatilitate",
};
