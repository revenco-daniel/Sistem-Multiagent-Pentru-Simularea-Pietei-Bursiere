import { useState } from "react";
import { Bar, BarChart, Cell, CartesianGrid, Label, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_AXIS_TICK, CHART_COLORS, CHART_GRID_STROKE, CHART_TOOLTIP_STYLE } from "../../styles/chartTheme";
import { ARCHETYPE_LABELS, ARCHETYPES, type Archetype } from "../../types/simulation";

export function CapitalTransferWithinArchetype() {
  const generationHistory = useSimulationStore((s) => s.generationHistory);
  const config = useSimulationStore((s) => s.config);
  const [spreadArchetype, setSpreadArchetype] = useState<Archetype>("retail_investor");
  const latest = generationHistory[generationHistory.length - 1];

  if (!latest) {
    return (
      <div className="panel">
        <div className="panel-title">Transfer de capital între agenți de același tip</div>
        <p className="empty-hint">Se populează la finalul primei generații.</p>
      </div>
    );
  }

  const spreadInitialCash = config ? config.initial_cash[spreadArchetype] : null;
  const spreadData = (latest.wealth_distribution[spreadArchetype] ?? [])
    .map((wealth) => (spreadInitialCash ? ((wealth - spreadInitialCash) / spreadInitialCash) * 100 : 0))
    .sort((a, b) => b - a)
    .map((pctChange, i) => ({ rank: i + 1, pctChange }));

  return (
    <div className="panel">
      <div className="panel-title-row">
        <div className="panel-title">
          Transfer de capital între agenți de același tip, % (generația {latest.generation})
        </div>
        <select
          value={spreadArchetype}
          onChange={(e) => setSpreadArchetype(e.target.value as Archetype)}
          style={{ maxWidth: 220 }}
        >
          {ARCHETYPES.map((archetype) => (
            <option key={archetype} value={archetype}>
              {ARCHETYPE_LABELS[archetype]}
            </option>
          ))}
        </select>
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={spreadData} margin={{ left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
          <XAxis dataKey="rank" tick={CHART_AXIS_TICK} />
          <YAxis tick={CHART_AXIS_TICK}>
            <Label value="%" angle={-90} position="insideLeft" fill={CHART_COLORS.textDim} fontSize={11} />
          </YAxis>
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            itemStyle={{ color: CHART_COLORS.textDim }}
            formatter={(value) => [`${Number(value).toFixed(2)}%`, "Variație"]}
            labelFormatter={() => ARCHETYPE_LABELS[spreadArchetype]}
          />
          <Bar dataKey="pctChange">
            {spreadData.map((entry) => (
              <Cell key={entry.rank} fill={entry.pctChange >= 0 ? CHART_COLORS.positive : CHART_COLORS.negative} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
