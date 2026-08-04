import { Bar, BarChart, Cell, CartesianGrid, Label, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_AXIS_TICK, CHART_COLORS, CHART_GRID_STROKE, CHART_TOOLTIP_STYLE } from "../../styles/chartTheme";
import { ARCHETYPE_LABELS, type Archetype } from "../../types/simulation";

export function CapitalTransferByArchetype() {
  const generationHistory = useSimulationStore((s) => s.generationHistory);
  const config = useSimulationStore((s) => s.config);
  const latest = generationHistory[generationHistory.length - 1];

  if (!latest) {
    return (
      <div className="panel">
        <div className="panel-title">Transfer de capital pe tip de agent</div>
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
      pctChange: initialCash ? ((avg - initialCash) / initialCash) * 100 : null,
    };
  });

  return (
    <div className="panel">
      <div className="panel-title">
        Transfer de capital pe tip de agent, % față de capitalul inițial (generația {latest.generation})
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
          <XAxis dataKey="name" tick={CHART_AXIS_TICK} />
          <YAxis tick={CHART_AXIS_TICK}>
            <Label value="%" angle={-90} position="insideLeft" fill={CHART_COLORS.textDim} fontSize={11} />
          </YAxis>
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            itemStyle={{ color: CHART_COLORS.textDim }}
            formatter={(value) => [`${Number(value).toFixed(2)}%`, "Variație"]}
          />
          <Bar dataKey="pctChange">
            {data.map((entry) => (
              <Cell key={entry.name} fill={(entry.pctChange ?? 0) >= 0 ? CHART_COLORS.positive : CHART_COLORS.negative} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
