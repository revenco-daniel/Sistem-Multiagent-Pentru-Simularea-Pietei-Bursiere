import { useSimulationStore } from "../../hooks/useSimulationStore";

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="stat">
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
    </div>
  );
}

export function StatusBar() {
  const status = useSimulationStore((s) => s.status);
  const tick = useSimulationStore((s) => s.tick);
  const day = useSimulationStore((s) => s.day);
  const generation = useSimulationStore((s) => s.generation);
  const lastTick = useSimulationStore((s) => s.lastTick);

  return (
    <div className="panel status-bar">
      <span className={`status-badge ${status}`}>{status}</span>
      <Stat label="Preț (u.m.)" value={lastTick ? lastTick.price.toFixed(2) : "—"} />
      <Stat label="Tick (nr.)" value={lastTick ? tick + 1 : tick} />
      <Stat label="Zi (zile)" value={lastTick ? day + 1 : day} />
      <Stat label="Generație (nr.)" value={generation} />
      <Stat label="Volum (buc., tick curent)" value={lastTick ? lastTick.volume.toFixed(1) : "—"} />
    </div>
  );
}
