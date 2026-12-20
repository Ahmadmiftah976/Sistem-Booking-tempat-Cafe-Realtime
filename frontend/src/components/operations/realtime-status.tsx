"use client";
import { useEffect, useState } from "react";
import { io, type Socket } from "socket.io-client";

type Envelope = {
  event_id?: string;
  branch_id?: string;
  active_connections?: number;
  unique_online_users?: number;
  timestamp?: string;
};

type EventMessage = {
  id: string;
  eventName: string;
  timestamp: string;
};

export function RealtimeStatus({
  branchId,
  websocketUrl,
  onResync,
}: {
  branchId: string;
  websocketUrl: string;
  onResync: () => Promise<void> | void;
}) {
  const [state, setState] = useState("Connecting");
  const [online, setOnline] = useState<number | null>(null);
  const [heartbeat, setHeartbeat] = useState<string | null>(null);
  const [messages, setMessages] = useState<EventMessage[]>([]);

  useEffect(() => {
    if (!branchId) return;
    let alive = true;
    let socket: Socket | null = null;
    let reconnectTimer: number | undefined;
    let retrying = false;
    const seen = new Set<string>();

    const recordMessage = (eventName: string, ts?: string) => {
      const stamp = ts ?? new Date().toISOString();
      setMessages((prev) => [{ id: `${eventName}-${Date.now()}-${prev.length}`, eventName, timestamp: stamp }, ...prev].slice(0, 6));
    };

    const connect = async () => {
      if (!alive || retrying) return;
      retrying = true;
      try {
        const ticketResponse = await fetch("/api/realtime/ticket", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ branch_id: branchId }),
        });
        if (!ticketResponse.ok) throw new Error("Realtime access unavailable");
        const { ticket } = (await ticketResponse.json()) as { ticket: string };
        if (!alive) return;
        socket = io(websocketUrl, {
          autoConnect: false,
          auth: { ticket, branch_id: branchId },
          reconnection: false,
          timeout: 5000,
        });
        socket.on("connect", () => {
          socket?.emit("branch:join", { branch_id: branchId }, async (ack: { ok: boolean }) => {
            if (!alive) return;
            if (!ack?.ok) {
              setState("Access denied");
              socket?.disconnect();
              return;
            }
            setState("Connected · resyncing");
            await onResync();
            if (alive) setState("Connected");
          });
        });
        socket.on("connect_error", () => {
          if (alive) {
            setState("Reconnecting");
            socket?.disconnect();
            schedule();
          }
        });
        socket.on("disconnect", () => {
          if (alive) {
            setState("Disconnected · reconnecting");
            schedule();
          }
        });
        for (const eventName of [
          "ONLINE_USERS_UPDATED",
          "SERVER_HEARTBEAT",
          "TABLE_AVAILABILITY_CHANGED",
          "BOOKING_CONFIRMED",
          "BOOKING_EXPIRED",
          "BOOKING_CANCELLED",
          "CUSTOMER_CHECKED_IN",
          "CUSTOMER_CHECKED_OUT",
          "TABLE_STATUS_CHANGED",
          "MENU_CATALOG_CHANGED",
        ]) {
          socket.on(eventName, (payload: Envelope) => {
            if (!alive || payload.branch_id !== branchId) return;
            if (payload.event_id) {
              if (seen.has(payload.event_id)) return;
              seen.add(payload.event_id);
              if (seen.size > 2000) seen.clear();
            }
            if (typeof payload.unique_online_users === "number") setOnline(payload.unique_online_users);
            if (payload.timestamp) setHeartbeat(payload.timestamp);
            recordMessage(eventName, payload.timestamp);
            if (eventName !== "ONLINE_USERS_UPDATED" && eventName !== "SERVER_HEARTBEAT") {
              void onResync();
            }
          });
        }
        socket.connect();
      } catch {
        if (alive) {
          setState("Offline · REST only");
          schedule();
        }
      } finally {
        retrying = false;
      }
    };
    const schedule = () => {
      if (alive && reconnectTimer === undefined) {
        reconnectTimer = window.setTimeout(() => {
          reconnectTimer = undefined;
          void connect();
        }, 2500);
      }
    };
    void connect();
    return () => {
      alive = false;
      if (reconnectTimer !== undefined) window.clearTimeout(reconnectTimer);
      socket?.removeAllListeners();
      socket?.disconnect();
    };
  }, [branchId, onResync, websocketUrl]);

  return (
    <div className="realtime-panel" role="status" aria-live="polite">
      <div className="realtime-summary">
        <span>Socket.IO <strong>{branchId ? state : "Disconnected"}</strong></span>
        <span>Online: <strong>{online !== null ? online : "—"}</strong></span>
        <span>Heartbeat: <strong>{heartbeat ? new Date(heartbeat).toLocaleTimeString() : "—"}</strong></span>
      </div>
      {messages.length > 0 && (
        <ul className="realtime-history" aria-label="Recent realtime events">
          {messages.map((item) => (
            <li key={item.id}>
              <span>{item.eventName}</span>
              <time>{new Date(item.timestamp).toLocaleTimeString()}</time>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
