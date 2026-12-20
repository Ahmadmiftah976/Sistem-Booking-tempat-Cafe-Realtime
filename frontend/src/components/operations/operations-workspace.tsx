"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import type { Branch, Organization } from "@/lib/server/workspace";
import { zonedDateTimeToIso } from "@/lib/booking/time";
import { RealtimeStatus } from "@/components/operations/realtime-status";

type Booking = { id: string; booking_code: string; branch_id: string; table_id: string; guest_count: number; start_at: string; end_at: string; status: string; total_amount: string; items: { menu_name: string; quantity: number }[]; payment: { status: string } | null };
type Table = { id: string; branch_id: string; table_code: string; capacity: number; operational_status: string; is_active: boolean };
type Menu = { id: string; branch_id: string; name: string; description: string | null; price: string; is_available: boolean };
type Report = { booking_counts: Record<string, number>; payment_counts: Record<string, number>; table_snapshot: Record<string, number>; metric_definitions?: Record<string, string>; branches?: { branch_id: string; branch_name: string; booking_counts: Record<string, number>; table_snapshot: Record<string, number> }[] };
type Mode = "monitoring" | "bookings" | "tables" | "menus" | "branch-report" | "owner-report";
function localDate(timezone: string | undefined) { try { return new Intl.DateTimeFormat("en-CA", { timeZone: timezone || "Asia/Makassar", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date()); } catch { return new Date().toISOString().slice(0, 10); } }

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, { ...init, cache: "no-store", headers: { ...(init?.body ? { "content-type": "application/json" } : {}), ...init?.headers } });
  const body = response.status === 204 ? undefined : await response.json().catch(() => undefined);
  if (!response.ok) throw new Error(typeof body?.detail === "string" ? body.detail : body?.detail?.message ?? `Request failed (${response.status}).`);
  return body as T;
}
async function allBranchBookings(branchId: string): Promise<Booking[]> {
  const rows: Booking[] = []; let offset = 0;
  while (true) {
    const page = await request<Booking[]>(`/api/staff?bookings=${branchId}&limit=200&offset=${offset}`);
    rows.push(...page);
    if (page.length < 200) return rows;
    offset += page.length;
  }
}

export function OperationsWorkspace({ mode, branches, organizations, websocketUrl }: { mode: Mode; branches: Branch[]; organizations: Organization[]; websocketUrl: string }) {
  const [branchId, setBranchId] = useState(branches[0]?.id ?? "");
  const [organizationId, setOrganizationId] = useState(organizations[0]?.id ?? "");
  const branch = branches.find((item) => item.id === branchId);
  const [date, setDate] = useState(() => localDate(branches[0]?.timezone)); const [start, setStart] = useState("10:00"); const [end, setEnd] = useState("12:00"); const [guests, setGuests] = useState(2);
  const [bookings, setBookings] = useState<Booking[]>([]); const [tables, setTables] = useState<Table[]>([]); const [menus, setMenus] = useState<Menu[]>([]); const [report, setReport] = useState<Report | null>(null);
  const [lookup, setLookup] = useState(""); const [message, setMessage] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false); const [syncedAt, setSyncedAt] = useState<string | null>(null);
  const title = ({ monitoring: "Branch monitoring", bookings: "Booking lookup", tables: "Table management", menus: "Menu management", "branch-report": "Branch dashboard & report", "owner-report": "Organization dashboard" } as const)[mode];

  const load = useCallback(async () => {
    if (mode === "owner-report") {
      if (!organizationId) return;
      try { setError(""); setBusy(true); const query = new URLSearchParams(); if (date) query.set("local_date", date); setReport(await request<Report>(`/api/staff?report-organization=${organizationId}&${query}`)); setSyncedAt(new Date().toISOString()); }
      catch (e) { setError(e instanceof Error ? e.message : "Report unavailable."); } finally { setBusy(false); } return;
    }
    if (!branchId) return;
    setBusy(true); setError(""); setMessage("");
    try {
      if (mode === "monitoring") {
        const [tableRows, bookingRows] = await Promise.all([request<Table[]>(`/api/staff?tables=${branchId}`), allBranchBookings(branchId)]);
        setTables(tableRows); setBookings(bookingRows);
        setSyncedAt(new Date().toISOString());
      } else if (mode === "bookings") { const [bookingRows, tableRows] = await Promise.all([allBranchBookings(branchId), request<Table[]>(`/api/staff?tables=${branchId}`)]); setBookings(bookingRows); setTables(tableRows); setSyncedAt(new Date().toISOString()); }
      else if (mode === "tables") { setTables(await request<Table[]>(`/api/staff?tables=${branchId}`)); setSyncedAt(new Date().toISOString()); }
      else if (mode === "menus") { setMenus(await request<Menu[]>(`/api/staff?menus=${branchId}`)); setSyncedAt(new Date().toISOString()); }
      else {
        const query = new URLSearchParams(); if (date && branch) query.set("local_date", date);
        setReport(await request<Report>(`/api/staff?report-branch=${branchId}&${query}`)); setSyncedAt(new Date().toISOString());
      }
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load branch data."); }
    finally { setBusy(false); }
  }, [branchId, branch, date, mode, organizationId]);
  useEffect(() => { const timer = window.setTimeout(() => { void load(); }, 0); return () => window.clearTimeout(timer); }, [load]);

  const filteredBookings = useMemo(() => bookings.filter((item) => !lookup.trim() || item.booking_code.toLowerCase().includes(lookup.trim().toLowerCase())), [bookings, lookup]);
  const overlap = (booking: Booking) => { if (!date || !branch) return false; try { const a = new Date(zonedDateTimeToIso(date, start, branch.timezone)).getTime(); const b = new Date(zonedDateTimeToIso(date, end, branch.timezone)).getTime(); return new Date(booking.start_at).getTime() < b && new Date(booking.end_at).getTime() > a; } catch { return false; } };
  const tableLabel = (table: Table) => {
    if (!table.is_active || table.operational_status === "MAINTENANCE") return "Unavailable";
    if (table.capacity < guests) return "Unavailable";
    if (table.operational_status === "CLEANING") return "Cleaning";
    const active = bookings.filter((item) => item.table_id === table.id && item.status === "CHECKED_IN");
    if (active.length) return "Occupied";
    if (bookings.some((item) => item.table_id === table.id && item.status === "CONFIRMED" && (date ? overlap(item) : true))) return "Reserved";
    return "Available";
  };
  const action = async (url: string, method: string, body: unknown, success: string) => { setBusy(true); setError(""); setMessage(""); try { await request(url, { method, body: body === undefined ? undefined : JSON.stringify(body) }); await load(); setMessage(success); } catch (e) { setError(e instanceof Error ? e.message : "Action failed."); } finally { setBusy(false); } };
  const editTable = (table: Table) => {
    const tableCode = window.prompt("Table code", table.table_code); if (tableCode === null) return;
    const capacity = Number(window.prompt("Capacity", String(table.capacity))); if (!Number.isInteger(capacity) || capacity < 1) return;
    const status = window.prompt("Operational status: ACTIVE, CLEANING, or MAINTENANCE", table.operational_status)?.toUpperCase();
    if (!status || !["ACTIVE", "CLEANING", "MAINTENANCE"].includes(status)) return;
    if (status !== table.operational_status && !window.confirm(`Change ${table.table_code} status to ${status}?`)) return;
    void action(`/api/staff?table=${table.id}`, "PUT", { table_code: tableCode.trim(), capacity, operational_status: status }, `Table ${table.table_code} updated.`);
  };
  const editMenu = (menu: Menu) => {
    const name = window.prompt("Menu name", menu.name); if (name === null || !name.trim()) return;
    const description = window.prompt("Menu description", menu.description ?? ""); if (description === null) return;
    const price = Number(window.prompt("Price in IDR", String(Number(menu.price)))); if (!Number.isFinite(price) || price < 0) return;
    void action(`/api/staff?menu=${menu.id}`, "PUT", { name: name.trim(), description, price }, `${menu.name} updated.`);
  };
  const selectedBranch = <label>Branch<select value={branchId} onChange={(event) => setBranchId(event.target.value)}>{branches.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.address}</option>)}</select></label>;
  const periodFilter = <label>Report date<input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label>;
  const cards = (data: Record<string, number> | undefined) => <div className="ops-counts">{Object.entries(data ?? {}).map(([name, value]) => <div key={name}><strong>{value}</strong><span>{name.replaceAll("_", " ")}</span></div>)}</div>;

  return <div className="ops-page"><header className="ops-heading"><div><p className="eyebrow">CAFÉSEAT · OPERATIONS</p><h1>{title}</h1><p>Backend data is authoritative. Simulated payment is not revenue.</p></div>{mode !== "owner-report" && branches.length > 0 && selectedBranch}{mode === "owner-report" && <label>Organization<select value={organizationId} onChange={(event) => setOrganizationId(event.target.value)}>{organizations.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></label>}</header>
    {mode === "monitoring" && <><section className="ops-filter"><label>Date<input type="date" value={date} onChange={(event) => setDate(event.target.value)} /></label><label>From<input type="time" value={start} onChange={(event) => setStart(event.target.value)} /></label><label>Until<input type="time" value={end} onChange={(event) => setEnd(event.target.value)} /></label><label>Guests<input type="number" min="1" max="100" value={guests} onChange={(event) => setGuests(Number(event.target.value))} /></label><button onClick={() => void load()} disabled={busy}>Refresh snapshot</button></section><p className="ops-meta">{branch?.address} · {branch?.timezone} · REST snapshot {syncedAt ? new Date(syncedAt).toLocaleTimeString() : "pending"}</p><div className="ops-realtime"><RealtimeStatus branchId={branchId} websocketUrl={websocketUrl} onResync={load} /></div><section className="ops-table-grid">{tables.map((table) => { const related = bookings.find((item) => item.table_id === table.id && (item.status === "CHECKED_IN" || item.status === "CONFIRMED" && (!date || overlap(item)))); return <article className="ops-table-row" key={table.id}><div><strong>{table.table_code}</strong><span>Seats {table.capacity}</span></div><span className={`ops-status ${tableLabel(table).toLowerCase()}`}>{tableLabel(table)}</span><div className="ops-table-meta">{related ? <small>{related.booking_code} · {related.status}</small> : null}</div><div className="ops-table-action">{table.operational_status === "CLEANING" ? <button disabled={busy} onClick={() => void action(`/api/staff?cleaning-complete=${table.id}`, "POST", {}, `Table ${table.table_code} is ready.`)}>Cleaning complete</button> : null}</div></article>; })}</section></>}
    {mode === "bookings" && <><div className="ops-filter"><label>Booking code<input value={lookup} onChange={(event) => setLookup(event.target.value)} placeholder="CS-…" /></label><button onClick={() => void load()} disabled={busy}>Search branch</button></div><div className="ops-list">{filteredBookings.map((booking) => <article key={booking.id}><div className="ops-list-top"><strong>{booking.booking_code}</strong><span className="ops-status">{booking.status}</span></div><p>Table {tables.find((item) => item.id === booking.table_id)?.table_code ?? "—"} · {booking.guest_count} guests · {new Date(booking.start_at).toLocaleString()}</p><p>Payment {booking.payment?.status ?? "Not available"} · {booking.items.map((item) => `${item.menu_name} × ${item.quantity}`).join(", ")}</p><div className="ops-actions">{booking.status === "CONFIRMED" && <button disabled={busy} onClick={() => void action(`/api/staff?check-in=${booking.id}`, "POST", {}, "Customer checked in.")}>Confirm check-in</button>}{booking.status === "CHECKED_IN" && <button disabled={busy} onClick={() => void action(`/api/staff?check-out=${booking.id}`, "POST", {}, "Checkout complete; table moved to cleaning.")}>Confirm checkout</button>}</div></article>)}{!busy && filteredBookings.length === 0 && <p>No matching bookings for this branch.</p>}</div></>}
    {(mode === "tables" || mode === "menus") && <><form className="ops-create" onSubmit={(event) => { event.preventDefault(); const form = new FormData(event.currentTarget); const body = mode === "tables" ? { table_code: String(form.get("table_code")), capacity: Number(form.get("capacity")), operational_status: "ACTIVE" } : { name: String(form.get("name")), description: String(form.get("description") || ""), price: String(form.get("price")), is_available: true }; void action(`/api/staff?${mode}=${branchId}`, "POST", body, `${mode === "tables" ? "Table" : "Menu"} created.`); }}><h2>Add {mode === "tables" ? "table" : "menu item"}</h2>{mode === "tables" ? <><label>Table code<input name="table_code" required /></label><label>Capacity<input name="capacity" type="number" min="1" required /></label></> : <><label>Name<input name="name" required /></label><label>Description<input name="description" /></label><label>Price (IDR)<input name="price" type="number" min="0" step="0.01" required /></label></>}<button disabled={busy}>Create</button></form><div className="ops-list">{mode === "tables" ? tables.map((table) => <article key={table.id}><strong>{table.table_code} · capacity {table.capacity} · {table.operational_status}</strong><div className="ops-actions"><button disabled={busy} onClick={() => editTable(table)}>Edit table</button><button disabled={busy} onClick={() => { if (window.confirm(`Deactivate table ${table.table_code}?`)) void action(`/api/staff?table=${table.id}`, "DELETE", undefined, `Table ${table.table_code} deactivated.`); }}>Deactivate</button></div></article>) : menus.map((menu) => <article key={menu.id}><strong>{menu.name} · Rp {Number(menu.price).toLocaleString("id-ID")} · {menu.is_available ? "Available" : "Inactive"}</strong><div className="ops-actions"><button disabled={busy} onClick={() => editMenu(menu)}>Edit menu</button><button disabled={busy} onClick={() => { if (menu.is_available && !window.confirm(`Deactivate ${menu.name}?`)) return; void action(`/api/staff?menu=${menu.id}`, "PUT", { is_available: !menu.is_available }, menu.is_available ? `${menu.name} deactivated.` : `${menu.name} available.`); }}>{menu.is_available ? "Deactivate" : "Make available"}</button></div></article>)}</div></>}
    {(mode === "branch-report" || mode === "owner-report") && <><div className="ops-filter">{periodFilter}<button disabled={busy} onClick={() => void load()}>Apply period</button></div>{report && <><h2>Bookings by current status</h2>{cards(report.booking_counts)}<h2>Payment attempts · simulated</h2>{cards(report.payment_counts)}<h2>Table snapshot</h2>{cards(report.table_snapshot)}{report.branches && <section className="ops-list"><h2>Branch comparison</h2>{report.branches.map((item) => <article key={item.branch_id}><strong>{item.branch_name}</strong>{cards(item.booking_counts)}</article>)}</section>}<details className="ops-details"><summary>Metric definitions</summary>{Object.entries(report.metric_definitions ?? {}).map(([key, value]) => <p key={key}><strong>{key}:</strong> {value}</p>)}</details></>}</>}
    {busy && <p role="status">Syncing with CafeSeat…</p>}{message && <p className="ops-success" role="status">{message}</p>}{error && <p className="auth-error" role="alert">{error}</p>}{!branches.length && mode !== "owner-report" && <p role="status">No authorized branch is available to this account.</p>}{mode === "owner-report" && !organizations.length && <p role="status">No owned organization is available to this account.</p>}
  </div>;
}
