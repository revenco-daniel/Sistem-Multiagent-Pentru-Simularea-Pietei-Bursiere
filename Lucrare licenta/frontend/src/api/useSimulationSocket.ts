import { useEffect, useRef } from "react";
import { WS_BASE_URL } from "./client";
import { useSimulationStore } from "../hooks/useSimulationStore";
import type { SimulationEvent } from "../types/simulation";

export function useSimulationSocket(simId: string | null) {
  const addTick = useSimulationStore((s) => s.addTick);
  const addGeneration = useSimulationStore((s) => s.addGeneration);
  const setStatus = useSimulationStore((s) => s.setStatus);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!simId) return;

    const socket = new WebSocket(`${WS_BASE_URL}/ws/simulations/${simId}`);
    socketRef.current = socket;

    socket.onmessage = (event) => {
      const message: SimulationEvent = JSON.parse(event.data);
      if (message.type === "tick") {
        addTick(message);
      } else if (message.type === "generation_end") {
        addGeneration(message);
      } else if (message.type === "status") {
        setStatus(message.status);
      }
    };

    socket.onerror = () => {};

    return () => {
      socket.close();
      socketRef.current = null;
    };
  }, [simId, addTick, addGeneration, setStatus]);
}
