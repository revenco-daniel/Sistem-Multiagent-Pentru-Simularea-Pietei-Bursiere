import { useEffect, useState } from "react";
import { api } from "../../api/client";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { ARCHETYPE_LABELS, ARCHETYPES, type Archetype, type SimulationConfig } from "../../types/simulation";

interface NumberFieldProps {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  step?: number;
  disabled?: boolean;
}

function NumberField({ label, value, onChange, min, max, step, disabled }: NumberFieldProps) {
  return (
    <div className="field">
      <label>{label}</label>
      <input
        type="number"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        disabled={disabled}
      />
    </div>
  );
}

export function ControlPanel() {
  const simId = useSimulationStore((s) => s.simId);
  const status = useSimulationStore((s) => s.status);
  const config = useSimulationStore((s) => s.config);
  const referenceSymbol = useSimulationStore((s) => s.referenceSymbol);
  const setSimId = useSimulationStore((s) => s.setSimId);
  const setConfig = useSimulationStore((s) => s.setConfig);
  const setStatus = useSimulationStore((s) => s.setStatus);
  const resetRun = useSimulationStore((s) => s.resetRun);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [calibrating, setCalibrating] = useState(false);
  const [fastForwarded, setFastForwarded] = useState(false);

  useEffect(() => {
    api
      .getDefaultConfig()
      .then(setConfig)
      .catch(() => setError("Nu s-a putut contacta backend-ul. Pornește-l cu: uvicorn app.main:app --reload"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!config) {
    return (
      <div className="panel">
        <div className="panel-title">Control</div>
        <p className="empty-hint">{error ?? "Se încarcă configurația implicită..."}</p>
      </div>
    );
  }

  const updateCount = (archetype: Archetype, value: number) => {
    const newCount = Math.max(0, value);
    const oldCount = config.agent_counts[archetype];
    const archetypeTotalCapital = config.initial_cash[archetype] * oldCount;
    const newPerAgentCash = newCount > 0 ? archetypeTotalCapital / newCount : config.initial_cash[archetype];
    setConfig({
      ...config,
      agent_counts: { ...config.agent_counts, [archetype]: newCount },
      initial_cash: { ...config.initial_cash, [archetype]: newPerAgentCash },
    });
  };

  const updateField = <K extends keyof SimulationConfig>(key: K, value: SimulationConfig[K]) => {
    setConfig({ ...config, [key]: value });
  };

  const handleStart = async () => {
    setLoading(true);
    setError(null);
    try {
      let activeSimId = simId;
      if (!activeSimId || status === "completed" || status === "error") {
        let effectiveConfig = config;
        setCalibrating(true);
        try {
          const result = await api.calibration(
            referenceSymbol,
            "3mo",
            config.fundamental_initial_value,
            config.ticks_per_day
          );
          effectiveConfig = { ...config, fundamental_volatility: result.fundamental_volatility };
          setConfig(effectiveConfig);
        } catch {
        } finally {
          setCalibrating(false);
        }

        const { simulation_id } = await api.createSimulation(effectiveConfig);
        activeSimId = simulation_id;
        setSimId(activeSimId);
        resetRun();
        setFastForwarded(false);
      }
      await api.start(activeSimId);
      setStatus("running");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const handlePause = async () => {
    if (!simId) return;
    await api.pause(simId);
    setStatus("paused");
  };

  const handleResume = async () => {
    if (!simId) return;
    await api.resume(simId);
    setStatus("running");
  };

  const handleReset = async () => {
    if (!simId) return;
    await api.reset(simId);
    setSimId(null);
    resetRun();
    setFastForwarded(false);
    try {
      setConfig(await api.getDefaultConfig());
    } catch {
    }
  };

  const handleFastForward = async () => {
    if (!simId) return;
    const result = await api.fastForward(simId);
    setFastForwarded(result.fast_forwarded);
    setStatus("running");
  };

  const isRunning = status === "running";
  const isPaused = status === "paused";

  return (
    <div className="panel">
      <div className="panel-title">Control simulare</div>

      {ARCHETYPES.map((archetype) => (
        <NumberField
          key={archetype}
          label={`${ARCHETYPE_LABELS[archetype]} (nr. agenți)`}
          min={0}
          value={config.agent_counts[archetype]}
          onChange={(value) => updateCount(archetype, value)}
          disabled={isRunning || isPaused}
        />
      ))}

      <div className="field-row">
        <NumberField
          label="Tick-uri / zi (nr.)"
          min={5}
          value={config.ticks_per_day}
          onChange={(value) => updateField("ticks_per_day", value)}
          disabled={isRunning || isPaused}
        />
        <NumberField
          label="Zile / generație (zile)"
          min={1}
          value={config.days_per_generation}
          onChange={(value) => updateField("days_per_generation", value)}
          disabled={isRunning || isPaused}
        />
      </div>

      <NumberField
        label="Generații (nr.)"
        min={1}
        value={config.max_generations}
        onChange={(value) => updateField("max_generations", value)}
        disabled={isRunning || isPaused}
      />

      <NumberField
        label="Volatilitate fundamentală / tick (u.m.)"
        step={0.01}
        min={0}
        value={config.fundamental_volatility}
        onChange={(value) => updateField("fundamental_volatility", value)}
        disabled={isRunning || isPaused}
      />
      <p className="empty-hint">Calibrat automat din {referenceSymbol} (3 luni)</p>

      <div className="field-row">
        <NumberField
          label="Rată mutație (0–1)"
          step={0.01}
          min={0}
          max={1}
          value={config.mutation_rate}
          onChange={(value) => updateField("mutation_rate", value)}
          disabled={isRunning || isPaused}
        />
        <NumberField
          label="Rată crossover (0–1)"
          step={0.05}
          min={0}
          max={1}
          value={config.crossover_rate}
          onChange={(value) => updateField("crossover_rate", value)}
          disabled={isRunning || isPaused}
        />
      </div>

      {error && <p className="empty-hint" style={{ color: "var(--down)" }}>{error}</p>}

      <div className="btn-row">
        {isRunning && (
          <button className="secondary" onClick={handlePause}>
            ⏸ Pauză
          </button>
        )}
        {isPaused && <button onClick={handleResume}>▶ Reluare</button>}
        {!isRunning && !isPaused && (
          <button onClick={handleStart} disabled={loading}>
            {calibrating ? "Se calibrează..." : "▶ Start"}
          </button>
        )}
        {(isRunning || isPaused) && (
          <button
            className="secondary"
            onClick={handleFastForward}
            title={fastForwarded ? "Revino la viteza normală de redare" : "Sări direct la simularea finalizată"}
          >
            {fastForwarded ? "⏵ Viteză normală" : "⏩ Fast forward"}
          </button>
        )}
        {simId && (
          <button className="secondary" onClick={handleReset}>
            ↺ Reset
          </button>
        )}
      </div>
    </div>
  );
}
