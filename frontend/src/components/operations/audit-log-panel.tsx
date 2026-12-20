"use client";
import { useEffect, useState } from "react";

type AuditSummary = {
  total_requests: number;
  frequency_by_status: Record<string, number>;
  endpoints_by_status: Record<string, string[]>;
  unique_ips: string[];
  unique_ip_count: number;
  recent_history: Array<{ ip_address: string; endpoint: string; status_code: number; recorded_at: string }>;
  persisted_logs: Array<{ id: string; ip_address: string | null; endpoint: string; status_code: number; action: string; created_at: string }>;
};

export function AuditLogPanel() {
  const [data, setData] = useState<AuditSummary | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/staff?audit-summary=1&limit=50", { cache: "no-store" });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? "Audit logs unavailable.");
      setData(body as AuditSummary);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load audit logs.");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    let alive = true;
    void (async () => {
      try {
        const response = await fetch("/api/staff?audit-summary=1&limit=50", { cache: "no-store" });
        const body = await response.json();
        if (!response.ok) throw new Error(body.detail ?? "Audit logs unavailable.");
        if (alive) setData(body as AuditSummary);
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : "Could not load audit logs.");
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  return (
    <div className="ops-page">
      <header className="ops-heading">
        <div>
          <p className="eyebrow">CAFESEAT · AUDIT LOG</p>
          <h1>Activity &amp; audit logs</h1>
          <p>In-memory tracker summary (namedtuple, Counter, defaultdict, set) paired with PostgreSQL audit_logs.</p>
        </div>
        <button onClick={() => void load()} disabled={busy}>
          {busy ? "Refreshing…" : "Refresh audit"}
        </button>
      </header>

      {error && <p className="auth-error" role="alert">{error}</p>}
      {!data && !error && <p role="status">Loading audit logs…</p>}

      {data && (
        <>
          <div className="ops-counts">
            <div><strong>{data.total_requests}</strong><span>Total requests (memory)</span></div>
            <div><strong>{data.unique_ip_count}</strong><span>Unique IPs</span></div>
            {Object.entries(data.frequency_by_status).map(([code, count]) => (
              <div key={code}><strong>{count}</strong><span>HTTP {code}</span></div>
            ))}
          </div>

          <h2>Endpoints by status code</h2>
          <div className="ops-list">
            {Object.entries(data.endpoints_by_status).map(([code, endpoints]) => (
              <article key={code}>
                <strong>HTTP {code}</strong>
                <p>{endpoints.join(", ")}</p>
              </article>
            ))}
            {Object.keys(data.endpoints_by_status).length === 0 && (
              <p className="ops-meta">No endpoint records captured in memory yet.</p>
            )}
          </div>

          <h2>Unique IP addresses</h2>
          <p className="ops-meta">{data.unique_ips.length ? data.unique_ips.join(", ") : "None recorded yet."}</p>

          <h2>Persisted history (PostgreSQL audit_logs)</h2>
          <div className="ops-list">
            {data.persisted_logs.map((row) => (
              <article key={row.id}>
                <div className="ops-list-top">
                  <strong>{row.action}</strong>
                  <span className="ops-status">{row.status_code}</span>
                </div>
                <p>{row.ip_address ?? "unknown"} · {new Date(row.created_at).toLocaleString()}</p>
              </article>
            ))}
            {data.persisted_logs.length === 0 && (
              <p className="ops-meta">No persisted audit logs yet.</p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
