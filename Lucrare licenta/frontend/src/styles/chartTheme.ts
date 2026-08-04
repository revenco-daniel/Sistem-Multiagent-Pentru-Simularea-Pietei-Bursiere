export const CHART_COLORS = {
  panelBg: "#171a21",
  panelBorder: "#2a2f3a",
  textDim: "#9aa1ad",
  accent: "#4fd1c5",
  positive: "#4fd1c5",
  negative: "#f87171",
} as const;

export const CHART_GRID_STROKE = CHART_COLORS.panelBorder;

export const CHART_AXIS_TICK = { fill: CHART_COLORS.textDim, fontSize: 11 } as const;

export const CHART_TOOLTIP_STYLE = {
  background: CHART_COLORS.panelBg,
  border: `1px solid ${CHART_COLORS.panelBorder}`,
} as const;
