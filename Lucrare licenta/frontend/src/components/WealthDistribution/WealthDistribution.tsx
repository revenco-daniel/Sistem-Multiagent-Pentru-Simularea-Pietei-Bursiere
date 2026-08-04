import { Bar, BarChart, CartesianGrid, Label, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_AXIS_TICK, CHART_COLORS, CHART_GRID_STROKE, CHART_TOOLTIP_STYLE } from "../../styles/chartTheme";
import { ARCHETYPE_LABELS, type Archetype } from "../../types/simulation";

export function WealthDistribution() {
  const generationHistory = useSimulationStore((s) => s.generationHistory);
  const config = useSimulationStore((s) => s.config);
  const latest = generationHistory[generationHistory.length - 1];

  if (!latest) {
    return (
      <div className="panel">
        <div className="panel-title">Distribuție avere pe tip de agent</div>
        <p className="empty-hint">Se populează la finalul primei generații.</p>
      </div>
    );
  }

  const archetypes = Object.keys(latest.wealth_distribution) as Archetype[];
  const data = archetypes.map((archetype) => {
    const values = latest.wealth_distribution[archetype];
    const avg = values.reduce((a, b) => a + b, 0) / values.length;
    const initialCash = config ? config.initial_cash[archetype] : null;
    return {
      name: ARCHETYPE_LABELS[archetype],
      initialCash: initialCash !== null ? Math.round(initialCash) : null,
      avgWealth: Math.round(avg),
    };
  });

  const totalInitial = config
    ? archetypes.reduce((sum, archetype) => sum + config.initial_cash[archetype] * config.agent_counts[archetype], 0)
    : null;
  const totalFinal = archetypes.reduce(
    (sum, archetype) => sum + latest.wealth_distribution[archetype].reduce((a, b) => a + b, 0),
    0
  );

  return (
    <div className="panel">
      <div className="panel-title">Avere pe tip de agent, u.m. (generația {latest.generation})</div>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
          <XAxis dataKey="name" tick={CHART_AXIS_TICK} />
          <YAxis tick={CHART_AXIS_TICK}>
            <Label value="u.m." angle={-90} position="insideLeft" fill={CHART_COLORS.textDim} fontSize={11} />
          </YAxis>
          <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={(value, name) => [`${Number(value)} u.m.`, name]} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          <Bar dataKey="initialCash" name="Capital inițial / agent" fill="#6b7280" />
          <Bar dataKey="avgWealth" name="Avere medie finală / agent" fill={CHART_COLORS.accent} />
        </BarChart>
      </ResponsiveContainer>
      <div style={{ textAlign: "center" }}>
        {totalInitial !== null && (
          <p className="empty-hint">Capital total inițial: {Math.round(totalInitial).toLocaleString("ro-RO")} u.m.</p>
        )}
        <p className="empty-hint">Capital total final: {Math.round(totalFinal).toLocaleString("ro-RO")} u.m.</p>
      </div>
    </div>
  );
}
