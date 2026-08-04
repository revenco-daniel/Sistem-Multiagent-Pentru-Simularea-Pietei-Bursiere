import { useEffect, useRef, useState } from "react";
import {
  createChart,
  createSeriesMarkers,
  LineSeries,
  LineStyle,
  type IChartApi,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type SeriesMarker,
  type UTCTimestamp,
} from "lightweight-charts";
import { useSimulationStore } from "../../hooks/useSimulationStore";
import { CHART_COLORS } from "../../styles/chartTheme";
import type { TickEvent } from "../../types/simulation";

type ViewMode = "tick" | "day";

interface SeriesPoint {
  time: UTCTimestamp;
  price: number;
  fundamental: number;
}

const BUBBLE_CRASH_THRESHOLD = 0.3;

function toSeriesData(history: TickEvent[], mode: ViewMode): SeriesPoint[] {
  if (mode === "tick") {
    return history.map((t) => ({ time: t.tick as UTCTimestamp, price: t.price, fundamental: t.fundamental_value }));
  }
  const byDay = new Map<number, SeriesPoint>();
  for (const t of history) {
    byDay.set(t.day, { time: t.day as UTCTimestamp, price: t.price, fundamental: t.fundamental_value });
  }
  return Array.from(byDay.values());
}

function computeBubbleCrashMarkers(data: SeriesPoint[]): SeriesMarker<UTCTimestamp>[] {
  const markers: SeriesMarker<UTCTimestamp>[] = [];
  const deviationAt = (i: number) => (data[i].fundamental > 0 ? (data[i].price - data[i].fundamental) / data[i].fundamental : 0);

  let i = 0;
  while (i < data.length) {
    if (Math.abs(deviationAt(i)) <= BUBBLE_CRASH_THRESHOLD) {
      i++;
      continue;
    }
    let peakIdx = i;
    let j = i;
    while (j < data.length && Math.abs(deviationAt(j)) > BUBBLE_CRASH_THRESHOLD) {
      if (Math.abs(deviationAt(j)) > Math.abs(deviationAt(peakIdx))) peakIdx = j;
      j++;
    }
    const peakDev = deviationAt(peakIdx);
    markers.push({
      time: data[peakIdx].time,
      position: peakDev > 0 ? "aboveBar" : "belowBar",
      color: peakDev > 0 ? CHART_COLORS.negative : "#63b3ed",
      shape: peakDev > 0 ? "arrowUp" : "arrowDown",
      text: `${peakDev > 0 ? "Bulă" : "Prăbușire"} ${(peakDev * 100).toFixed(0)}%`,
    });
    i = j;
  }
  return markers;
}

export function PriceChart() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const fundamentalSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const markersRef = useRef<ISeriesMarkersPluginApi<UTCTimestamp> | null>(null);
  const lastPlottedKey = useRef<number>(-1);
  const justHydratedRef = useRef(false);
  const viewModeRef = useRef<ViewMode>("tick");
  const [viewMode, setViewModeState] = useState<ViewMode>("tick");

  const setViewMode = (mode: ViewMode) => {
    viewModeRef.current = mode;
    setViewModeState(mode);
  };

  const lastTick = useSimulationStore((s) => s.lastTick);
  const tickHistory = useSimulationStore((s) => s.tickHistory);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      height: 320,
      layout: { background: { color: "transparent" }, textColor: CHART_COLORS.textDim },
      grid: { vertLines: { color: CHART_COLORS.panelBorder }, horzLines: { color: CHART_COLORS.panelBorder } },
      timeScale: {
        timeVisible: false,
        secondsVisible: false,
        tickMarkFormatter: (time: number) => String(time),
        minBarSpacing: 0.02,
      },
      localization: {
        timeFormatter: (time: number) => (viewModeRef.current === "tick" ? `Tick ${time}` : `Zi ${time}`),
      },
      rightPriceScale: { borderColor: CHART_COLORS.panelBorder },
    });
    const series = chart.addSeries(LineSeries, {
      color: CHART_COLORS.accent,
      lineWidth: 2,
      priceFormat: { type: "custom", formatter: (price: number) => `${price.toFixed(2)} u.m.`, minMove: 0.01 },
    });
    const fundamentalSeries = chart.addSeries(LineSeries, {
      color: "#fbbf24",
      lineWidth: 1,
      lineStyle: LineStyle.Dashed,
      priceFormat: { type: "custom", formatter: (price: number) => `${price.toFixed(2)} u.m.`, minMove: 0.01 },
    });
    chartRef.current = chart;
    seriesRef.current = series;
    fundamentalSeriesRef.current = fundamentalSeries;
    markersRef.current = createSeriesMarkers(series as unknown as ISeriesApi<"Line", UTCTimestamp>, []);

    const resize = () => {
      if (containerRef.current) chart.applyOptions({ width: containerRef.current.clientWidth });
    };
    resize();
    window.addEventListener("resize", resize);

    return () => {
      window.removeEventListener("resize", resize);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
      fundamentalSeriesRef.current = null;
      markersRef.current = null;
      lastPlottedKey.current = -1;
    };
  }, []);

  useEffect(() => {
    if (!seriesRef.current || !fundamentalSeriesRef.current || !chartRef.current) return;
    const data = toSeriesData(tickHistory, viewMode);
    seriesRef.current.setData(data.map((d) => ({ time: d.time, value: d.price })));
    fundamentalSeriesRef.current.setData(data.map((d) => ({ time: d.time, value: d.fundamental })));
    markersRef.current?.setMarkers(computeBubbleCrashMarkers(data));
    lastPlottedKey.current = data.length ? Number(data[data.length - 1].time) : -1;
    chartRef.current.timeScale().fitContent();
    justHydratedRef.current = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tickHistory.length === 0, viewMode]);

  useEffect(() => {
    if (!seriesRef.current || !fundamentalSeriesRef.current || !lastTick) return;
    const key = viewMode === "tick" ? lastTick.tick : lastTick.day;
    if (key < lastPlottedKey.current) return;
    if (justHydratedRef.current && key === lastPlottedKey.current) {
      justHydratedRef.current = false;
      return;
    }
    justHydratedRef.current = false;
    seriesRef.current.update({ time: key as UTCTimestamp, value: lastTick.price });
    fundamentalSeriesRef.current.update({ time: key as UTCTimestamp, value: lastTick.fundamental_value });
    lastPlottedKey.current = key;
  }, [lastTick, viewMode]);

  return (
    <div className="panel">
      <div className="panel-title-row">
        <div className="panel-title">
          Preț (live, u.m.) &middot; axa X: {viewMode === "tick" ? "tick-uri (nr.)" : "zile (nr.)"}
        </div>
        <div className="btn-row">
          <button
            type="button"
            className={viewMode === "tick" ? "" : "secondary"}
            onClick={() => setViewMode("tick")}
          >
            Per tick
          </button>
          <button type="button" className={viewMode === "day" ? "" : "secondary"} onClick={() => setViewMode("day")}>
            Per zi
          </button>
        </div>
      </div>
      <div className="legend-grid">
        <span>Linie continuă: preț tranzacționat</span>
        <span>Linie punctată: valoare fundamentală</span>
        <span>
          Săgeți: episoade cu deviație de peste {BUBBLE_CRASH_THRESHOLD * 100}% (roșu = bulă, albastru = prăbușire)
        </span>
      </div>
      <div ref={containerRef} />
      {!lastTick && <p className="empty-hint">Apasă Start pentru a începe simularea.</p>}
    </div>
  );
}
