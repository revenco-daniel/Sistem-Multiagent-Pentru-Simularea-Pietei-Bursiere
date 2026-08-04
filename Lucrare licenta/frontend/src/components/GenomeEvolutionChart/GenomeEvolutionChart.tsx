import { useEffect, useState } from "react";
import { CartesianGrid, Label, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_AXIS_TICK, CHART_COLORS, CHART_GRID_STROKE, CHART_TOOLTIP_STYLE } from "../../styles/chartTheme";
import { ARCHETYPE_LABELS, ARCHETYPES, GENE_LABELS, type Archetype, type GenomeSpecResponse } from "../../types/simulation";

const LINE_COLORS = [CHART_COLORS.accent, "#f6ad55", "#f687b3", "#63b3ed", "#a78bfa", "#facc15"];

export function GenomeEvolutionChart() {
  const generationHistory = useSimulationStore((s) => s.generationHistory);
  const [archetype, setArchetype] = useState<Archetype>("retail_investor");
  const [genomeSpec, setGenomeSpec] = useState<GenomeSpecResponse | null>(null);

  useEffect(() => {
    api.getGenomeSpec().then(setGenomeSpec).catch(() => setGenomeSpec(null));
  }, []);

  if (generationHistory.length === 0) {
    return (
      <div className="panel">
        <div className="panel-title">Evoluție genom pe generații</div>
        <p className="empty-hint">Se populează la finalul primei generații.</p>
      </div>
    );
  }

  const specs = genomeSpec?.[archetype] ?? [];
  const data = generationHistory.map((g) => {
    const row: Record<string, number> = { generation: g.generation };
    for (const spec of specs) {
      const mean = g.genome_summary[archetype]?.[spec.name]?.mean ?? spec.low;
      const range = spec.high - spec.low;
      row[spec.name] = range > 0 ? ((mean - spec.low) / range) * 100 : 0;
    }
    return row;
  });

  return (
    <div className="panel">
      <div className="panel-title-row">
        <div className="panel-title">Evoluție genom pe generații, % din intervalul genei</div>
        <select value={archetype} onChange={(e) => setArchetype(e.target.value as Archetype)} style={{ maxWidth: 220 }}>
          {ARCHETYPES.map((a) => (
            <option key={a} value={a}>
              {ARCHETYPE_LABELS[a]}
            </option>
          ))}
        </select>
      </div>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
          <XAxis dataKey="generation" tick={CHART_AXIS_TICK}>
            <Label value="Generație (nr.)" position="insideBottom" offset={-4} fill={CHART_COLORS.textDim} fontSize={11} />
          </XAxis>
          <YAxis domain={[0, 100]} tick={CHART_AXIS_TICK}>
            <Label value="%" angle={-90} position="insideLeft" fill={CHART_COLORS.textDim} fontSize={11} />
          </YAxis>
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            wrapperStyle={{ zIndex: 10 }}
            formatter={(value, name) => [`${Number(value).toFixed(1)}%`, name]}
          />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {specs.map((spec, i) => (
            <Line
              key={spec.name}
              type="monotone"
              dataKey={spec.name}
              name={GENE_LABELS[spec.name] ?? spec.name}
              stroke={LINE_COLORS[i % LINE_COLORS.length]}
              dot={false}
              strokeWidth={2}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
