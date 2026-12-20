"use client";
import { useEffect, useState } from "react";
import Link from "next/link";

type DirectoryItem = {
  id: string;
  name: string;
  address: string;
  timezone: string;
  organizationName: string;
};

export function CsrDirectory() {
  const [items, setItems] = useState<DirectoryItem[] | null>(null);
  const [fetchedAt, setFetchedAt] = useState<string | null>(null);
  const [error, setError] = useState("");

  const load = async () => {
    setError("");
    setItems(null);
    try {
      const response = await fetch("/api/customer?directory=1", { cache: "no-store" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Could not load cafe directory.");
      setItems(data.items ?? []);
      setFetchedAt(data.fetchedAt ?? new Date().toISOString());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not reach cafe directory.");
    }
  };

  useEffect(() => {
    let alive = true;
    void (async () => {
      try {
        const response = await fetch("/api/customer?directory=1", { cache: "no-store" });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail ?? "Could not load cafe directory.");
        if (alive) {
          setItems(data.items ?? []);
          setFetchedAt(data.fetchedAt ?? new Date().toISOString());
        }
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : "Could not reach cafe directory.");
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  if (error) {
    return (
      <section className="public-error" role="alert">
        <span className="empty-index">!</span>
        <h2>Directory could not be loaded.</h2>
        <p>{error}</p>
        <button className="text-action" onClick={() => void load()}>Try again ↻</button>
      </section>
    );
  }

  if (!items) {
    return (
      <section className="render-loading" role="status">
        <p>Loading cafe directory in browser (CSR)…</p>
        <div className="skeleton-stack">
          <span className="skeleton skeleton-long" />
          <span className="skeleton" />
          <span className="skeleton skeleton-short" />
        </div>
      </section>
    );
  }

  return (
    <>
      <p className="ops-meta">
        Mode: <strong>CSR</strong> · {items.length} active branches · fetched at{" "}
        {fetchedAt ? new Date(fetchedAt).toLocaleTimeString() : "—"}
      </p>
      {items.length ? (
        <div className="directory-list">
          {items.map((item, index) => (
            <article className="directory-row" key={item.id}>
              <span className="row-number">{String(index + 1).padStart(2, "0")}</span>
              <div>
                <span className="org-name">{item.organizationName}</span>
                <h2>{item.name}</h2>
                <p>{item.address}</p>
              </div>
              <span className="directory-zone">{item.timezone}</span>
              <Link className="row-arrow" href={`/cafes/${item.id}`} aria-label={`View ${item.name}`}>↗</Link>
            </article>
          ))}
        </div>
      ) : (
        <p className="api-note">No active branches are listed yet.</p>
      )}
    </>
  );
}
