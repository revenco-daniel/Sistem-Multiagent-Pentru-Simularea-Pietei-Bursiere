import { useSimulationStore } from "../../hooks/useSimulationStore";

export function OrderBookPanel() {
  const lastTick = useSimulationStore((s) => s.lastTick);

  if (!lastTick) {
    return (
      <div className="panel">
        <div className="panel-title">Order book</div>
        <p className="empty-hint">Fără date încă.</p>
      </div>
    );
  }

  const { bids, asks } = lastTick.order_book_snapshot;
  const spread =
    lastTick.best_bid != null && lastTick.best_ask != null ? (lastTick.best_ask - lastTick.best_bid).toFixed(2) : "—";

  return (
    <div className="panel">
      <div className="panel-title">Order book &middot; spread: {spread} u.m.</div>
      <table className="depth-table">
        <thead>
          <tr>
            <td className="empty-hint">Bid preț (u.m.)</td>
            <td className="empty-hint">Bid vol (buc.)</td>
            <td className="empty-hint">Ask preț (u.m.)</td>
            <td className="empty-hint">Ask vol (buc.)</td>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: Math.max(bids.length, asks.length, 1) }).map((_, i) => (
            <tr key={i}>
              <td className="depth-bid">{bids[i] ? bids[i][0].toFixed(2) : ""}</td>
              <td className="depth-bid">{bids[i] ? bids[i][1].toFixed(1) : ""}</td>
              <td className="depth-ask">{asks[i] ? asks[i][0].toFixed(2) : ""}</td>
              <td className="depth-ask">{asks[i] ? asks[i][1].toFixed(1) : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
