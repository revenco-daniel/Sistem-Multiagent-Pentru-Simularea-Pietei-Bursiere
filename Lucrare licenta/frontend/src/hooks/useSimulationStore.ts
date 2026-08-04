import { create } from "zustand";
import type { GenerationEvent, SimulationConfig, StylizedFactsResponse, TickEvent } from "../types/simulation";

interface SimulationStoreState {
  simId: string | null;
  status: string;
  tick: number;
  day: number;
  generation: number;
  lastTick: TickEvent | null;
  tickHistory: TickEvent[];
  generationHistory: GenerationEvent[];
  config: SimulationConfig | null;

  referenceSymbol: string;
  stylizedFacts: StylizedFactsResponse | null;
  stylizedFactsLoading: boolean;
  stylizedFactsError: string | null;

  setSimId: (id: string | null) => void;
  setConfig: (config: SimulationConfig) => void;
  setStatus: (status: string) => void;
  addTick: (event: TickEvent) => void;
  addGeneration: (event: GenerationEvent) => void;
  hydrateHistory: (ticks: TickEvent[], generations: GenerationEvent[]) => void;
  resetRun: () => void;

  setReferenceSymbol: (symbol: string) => void;
  setStylizedFacts: (result: StylizedFactsResponse | null) => void;
  setStylizedFactsLoading: (loading: boolean) => void;
  setStylizedFactsError: (error: string | null) => void;
}

const MAX_TICK_HISTORY = 100_000;
const SIM_ID_STORAGE_KEY = "stock-market-mas-ga:simId";

function loadPersistedSimId(): string | null {
  try {
    return localStorage.getItem(SIM_ID_STORAGE_KEY);
  } catch {
    return null;
  }
}

function persistSimId(id: string | null): void {
  try {
    if (id) localStorage.setItem(SIM_ID_STORAGE_KEY, id);
    else localStorage.removeItem(SIM_ID_STORAGE_KEY);
  } catch {}
}

export const useSimulationStore = create<SimulationStoreState>((set) => ({
  simId: loadPersistedSimId(),
  status: "idle",
  tick: 0,
  day: 0,
  generation: 0,
  lastTick: null,
  tickHistory: [],
  generationHistory: [],
  config: null,

  referenceSymbol: "^GSPC",
  stylizedFacts: null,
  stylizedFactsLoading: false,
  stylizedFactsError: null,

  setSimId: (id) => {
    persistSimId(id);
    set({ simId: id });
  },
  setConfig: (config) => set({ config }),
  setStatus: (status) => set({ status }),

  addTick: (event) =>
    set((state) => {
      const tickHistory = [...state.tickHistory, event];
      if (tickHistory.length > MAX_TICK_HISTORY) tickHistory.shift();
      return {
        lastTick: event,
        tickHistory,
        tick: event.tick,
        day: event.day,
        generation: event.generation,
      };
    }),

  addGeneration: (event) =>
    set((state) => ({
      generationHistory: [...state.generationHistory, event],
      generation: event.generation,
    })),

  hydrateHistory: (ticks, generations) =>
    set((state) => {
      const last = ticks.length ? ticks[ticks.length - 1] : null;
      const lastGeneration = generations.length ? generations[generations.length - 1] : null;
      return {
        tickHistory: ticks,
        generationHistory: generations,
        lastTick: last,
        tick: last ? last.tick : state.tick,
        day: last ? last.day : state.day,
        generation: last ? last.generation : lastGeneration ? lastGeneration.generation : state.generation,
      };
    }),

  resetRun: () =>
    set({
      tick: 0,
      day: 0,
      generation: 0,
      lastTick: null,
      tickHistory: [],
      generationHistory: [],
      status: "idle",
      stylizedFacts: null,
      stylizedFactsError: null,
    }),

  setReferenceSymbol: (symbol) => set({ referenceSymbol: symbol }),
  setStylizedFacts: (result) => set({ stylizedFacts: result }),
  setStylizedFactsLoading: (loading) => set({ stylizedFactsLoading: loading }),
  setStylizedFactsError: (error) => set({ stylizedFactsError: error }),
}));
