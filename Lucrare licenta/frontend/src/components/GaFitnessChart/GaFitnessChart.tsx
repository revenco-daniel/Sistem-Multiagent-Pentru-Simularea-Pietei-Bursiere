import { CartesianGrid, Label, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_AXIS_TICK, CHART_COLORS, CHART_GRID_STROKE, CHART_TOOLTIP_STYLE } from "../../styles/chartTheme";
import { ARCHETYPE_LABELS, ARCHETYPES } from "../../types/simulation";

const COLORS: Record<string, string> = {
  retail_investor: CHART_COLORS.accent,
  institutional_investor: "#f6ad55",
  broker_dealer: "#63b3ed",
  market_maker: "#f687b3",
};

export function GaFitnessChart() {
  const generationHistory = useSimulationStore((s) => s.generationHistory);

  if (generationHistory.length === 0) {
    return (
      <div className="panel">
        <div className="panel-title">Evoluție algoritmi genetici</div>
        <p className="empty-hint">Se populează la finalul primei generații.</p>
      </div>
    );
  }

  const data = generationHistory.map((g) => {
    const row: Record<string, number> = { generation: g.generation };
    for (const archetype of ARCHETYPES) {
      row[archetype] = (g.fitness_stats[archetype]?.mean ?? 0) * 100;
    }
    return row;
  });

  return (
    <div className="panel">
      <div className="panel-title">Evoluție algoritmi genetici pe generații, %</div>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
          <XAxis dataKey="generation" tick={CHART_AXIS_TICK}>
            <Label value="Generație (nr.)" position="insideBottom" offset={-4} fill={CHART_COLORS.textDim} fontSize={11} />
          </XAxis>
          <YAxis tick={CHART_AXIS_TICK}>
            <Label value="Fitness (%)" angle={-90} position="insideLeft" fill={CHART_COLORS.textDim} fontSize={11} />
          </YAxis>
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            formatter={(value, name) => [
              `${Number(value).toFixed(2)} %`,
              ARCHETYPE_LABELS[name as keyof typeof ARCHETYPE_LABELS] ?? name,
            ]}
          />
          <Legend
            formatter={(value) => ARCHETYPE_LABELS[value as keyof typeof ARCHETYPE_LABELS] ?? value}
            wrapperStyle={{ fontSize: 11 }}
          />
          {ARCHETYPES.map((archetype) => (
            <Line
              key={archetype}
              type="monotone"
              dataKey={archetype}
              stroke={COLORS[archetype]}
              dot={false}
              strokeWidth={2}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
