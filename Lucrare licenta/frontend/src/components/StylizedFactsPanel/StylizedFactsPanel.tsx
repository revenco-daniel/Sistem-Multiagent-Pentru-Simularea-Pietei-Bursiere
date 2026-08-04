import { useSimulationStore } from "../../hooks/useSimulationStore";
import type { StylizedFactsResponse } from "../../types/simulation";

const STAT_KEYS: (keyof StylizedFactsResponse["simulation"])[] = [
  "n_days",
  "excess_kurtosis",
  "return_autocorr_lag1",
  "vol_clustering_lag1",
  "annualized_volatility",
];

const PERCENT_KEYS = new Set<keyof StylizedFactsResponse["simulation"]>(["annualized_volatility"]);
const UNIT_SUFFIX: Partial<Record<keyof StylizedFactsResponse["simulation"], string>> = {
  n_days: " zile",
  annualized_volatility: " %",
};

function formatStat(key: keyof StylizedFactsResponse["simulation"], value: number | null): string {
  if (value == null) return "—";
  const scaled = PERCENT_KEYS.has(key) ? value * 100 : value;
  return `${scaled.toFixed(key === "n_days" ? 0 : 4)}${UNIT_SUFFIX[key] ?? ""}`;
}

const REFERENCE_SYMBOLS: { value: string; label: string }[] = [
  { value: "^GSPC", label: "S&P 500 (^GSPC)" },
  { value: "^DJI", label: "Dow Jones Industrial Average (^DJI)" },
  { value: "^IXIC", label: "Nasdaq Composite (^IXIC)" },
  { value: "^GDAXI", label: "DAX (^GDAXI)" },
  { value: "AAPL", label: "Apple (AAPL)" },
  { value: "BTC-USD", label: "Bitcoin (BTC-USD)" },
];

export function StylizedFactsPanel() {
  const status = useSimulationStore((s) => s.status);
  const referenceSymbol = useSimulationStore((s) => s.referenceSymbol);
  const setReferenceSymbol = useSimulationStore((s) => s.setReferenceSymbol);
  const loading = useSimulationStore((s) => s.stylizedFactsLoading);
  const error = useSimulationStore((s) => s.stylizedFactsError);
  const result = useSimulationStore((s) => s.stylizedFacts);

  return (
    <div className="panel">
      <div className="panel-title">Simulare vs. Piață reală</div>
      <p className="empty-hint">
        La finalul unei simulări, comparația se calculează automat din datele simulării rulate, față de date
        istorice reale (Yahoo Finance).
        <br />
        Schimbă simbolul de referință pentru a recalcula.
      </p>

      <div className="field" style={{ marginTop: 12, maxWidth: 320, marginLeft: "auto", marginRight: "auto", textAlign: "center" }}>
        <label>Simbol referință</label>
        <select value={referenceSymbol} onChange={(e) => setReferenceSymbol(e.target.value)}>
          {REFERENCE_SYMBOLS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {loading && <p className="empty-hint">Se calculează comparația...</p>}

      {error && (
        <p className="empty-hint" style={{ color: "var(--down)" }}>
          {error}
        </p>
      )}

      {!loading && !result && status !== "completed" && (
        <p className="empty-hint">Pornește și lasă o simulare să ajungă la final pentru a vedea comparația.</p>
      )}

      {result && (
        <div style={{ marginTop: 16, overflowX: "auto" }}>
          <table className="depth-table" style={{ width: "100%" }}>
            <thead>
              <tr>
                <td className="empty-hint">Statistică</td>
                <td className="empty-hint" style={{ textAlign: "right" }}>
                  Simulare
                </td>
                <td className="empty-hint" style={{ textAlign: "right" }}>
                  {result.real_symbol}
                </td>
              </tr>
            </thead>
            <tbody>
              {STAT_KEYS.map((key) => (
                <tr key={key}>
                  <td>{result.labels[key]}</td>
                  <td style={{ textAlign: "right" }}>{formatStat(key, result.simulation[key])}</td>
                  <td style={{ textAlign: "right" }}>{result.real ? formatStat(key, result.real[key]) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {result.real_error && (
            <p className="empty-hint" style={{ color: "var(--down)", marginTop: 8 }}>
              Nu s-au putut prelua date reale: {result.real_error}
            </p>
          )}
          <p className="empty-hint" style={{ marginTop: 10 }}>
            Comparație calitativă a regularităților statistice documentate în literatură, nu o calibrare cantitativă
            a simulării față de piața reală.
          </p>
        </div>
      )}
    </div>
  );
}
