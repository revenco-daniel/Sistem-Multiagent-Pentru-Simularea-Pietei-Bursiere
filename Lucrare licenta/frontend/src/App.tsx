import { useEffect } from "react";
import "./styles/global.css";
import { ControlPanel } from "./components/ControlPanel/ControlPanel";
import { StatusBar } from "./components/StatusBar/StatusBar";
import { PriceChart } from "./components/PriceChart/PriceChart";
import { OrderBookPanel } from "./components/OrderBookPanel/OrderBookPanel";
import { WealthDistribution } from "./components/WealthDistribution/WealthDistribution";
import { CapitalTransferByArchetype } from "./components/CapitalTransferByArchetype/CapitalTransferByArchetype";
import { CapitalTransferWithinArchetype } from "./components/CapitalTransferWithinArchetype/CapitalTransferWithinArchetype";
import { GaFitnessChart } from "./components/GaFitnessChart/GaFitnessChart";
import { GenomeEvolutionChart } from "./components/GenomeEvolutionChart/GenomeEvolutionChart";
import { StylizedFactsPanel } from "./components/StylizedFactsPanel/StylizedFactsPanel";
import { useSimulationSocket } from "./api/useSimulationSocket";
import { useSimulationStore } from "./hooks/useSimulationStore";
import { api } from "./api/client";

function App() {
  const simId = useSimulationStore((s) => s.simId);
  const status = useSimulationStore((s) => s.status);
  const referenceSymbol = useSimulationStore((s) => s.referenceSymbol);
  const hydrateHistory = useSimulationStore((s) => s.hydrateHistory);
  const setStatus = useSimulationStore((s) => s.setStatus);
  const setSimId = useSimulationStore((s) => s.setSimId);
  const setStylizedFacts = useSimulationStore((s) => s.setStylizedFacts);
  const setStylizedFactsLoading = useSimulationStore((s) => s.setStylizedFactsLoading);
  const setStylizedFactsError = useSimulationStore((s) => s.setStylizedFactsError);

  useSimulationSocket(simId);

  useEffect(() => {
    if (!simId) return;
    Promise.all([api.history(simId), api.status(simId)])
      .then(([history, status]) => {
        hydrateHistory(history.ticks, history.generations);
        setStatus(status.status);
      })
      .catch(() => {
        setSimId(null);
      });
  }, [simId, hydrateHistory, setStatus, setSimId]);

  useEffect(() => {
    if (status !== "completed" || !simId) return;
    setStylizedFactsLoading(true);
    setStylizedFactsError(null);
    api
      .simulationStylizedFacts(simId, referenceSymbol, "5y")
      .then((result) => setStylizedFacts(result))
      .catch((e) => setStylizedFactsError(e instanceof Error ? e.message : String(e)))
      .finally(() => setStylizedFactsLoading(false));
  }, [status, simId, referenceSymbol, setStylizedFacts, setStylizedFactsLoading, setStylizedFactsError]);

  return (
    <div className="app-shell">
      <div className="app-title">Sistem Multiagent pentru simularea pieței bursiere</div>

      <div className="dashboard-grid">
        <ControlPanel />
        <div className="right-col">
          <StatusBar />
          <PriceChart />
          <div className="two-col">
            <OrderBookPanel />
            <WealthDistribution />
          </div>
          <div className="two-col">
            <CapitalTransferByArchetype />
            <CapitalTransferWithinArchetype />
          </div>
          <GaFitnessChart />
          <GenomeEvolutionChart />
          <StylizedFactsPanel />
        </div>
      </div>
    </div>
  );
}

export default App;
