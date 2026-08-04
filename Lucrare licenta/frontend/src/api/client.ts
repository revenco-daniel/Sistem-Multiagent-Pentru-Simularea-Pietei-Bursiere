import type {
  CalibrationResponse,
  GenomeSpecResponse,
  HistoryResponse,
  SimulationConfig,
  SimulationStatusResponse,
  StylizedFactsRequest,
  StylizedFactsResponse,
} from "../types/simulation";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
export const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`Request failed: ${options?.method ?? "GET"} ${path} -> ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDefaultConfig: () => request<SimulationConfig>("/api/config/defaults"),

  getGenomeSpec: () => request<GenomeSpecResponse>("/api/config/genome-spec"),

  createSimulation: (config: SimulationConfig) =>
    request<{ simulation_id: string }>("/api/simulations", {
      method: "POST",
      body: JSON.stringify({ config }),
    }),

  start: (simId: string) => request<{ status: string }>(`/api/simulations/${simId}/start`, { method: "POST" }),

  pause: (simId: string) => request<{ status: string }>(`/api/simulations/${simId}/pause`, { method: "POST" }),

  resume: (simId: string) => request<{ status: string }>(`/api/simulations/${simId}/resume`, { method: "POST" }),

  reset: (simId: string) => request<{ status: string }>(`/api/simulations/${simId}/reset`, { method: "POST" }),

  fastForward: (simId: string) =>
    request<{ status: string; fast_forwarded: boolean }>(`/api/simulations/${simId}/fast-forward`, { method: "POST" }),

  status: (simId: string) => request<SimulationStatusResponse>(`/api/simulations/${simId}/status`),

  history: (simId: string, sinceTick = 0) =>
    request<HistoryResponse>(`/api/simulations/${simId}/history?since_tick=${sinceTick}`),

  analyzeStylizedFacts: (payload: StylizedFactsRequest) =>
    request<StylizedFactsResponse>("/api/analysis/stylized-facts", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  simulationStylizedFacts: (simId: string, symbol: string, historyRange: string) =>
    request<StylizedFactsResponse>(
      `/api/simulations/${simId}/stylized-facts?symbol=${encodeURIComponent(symbol)}&history_range=${encodeURIComponent(historyRange)}`
    ),

  calibration: (symbol: string, historyRange: string, fundamentalInitialValue: number, ticksPerDay: number) =>
    request<CalibrationResponse>(
      `/api/analysis/calibration?symbol=${encodeURIComponent(symbol)}&history_range=${encodeURIComponent(historyRange)}` +
        `&fundamental_initial_value=${fundamentalInitialValue}&ticks_per_day=${ticksPerDay}`
    ),
};
