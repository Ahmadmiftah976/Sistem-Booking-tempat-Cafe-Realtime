import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "quiet" | "danger"; loading?: boolean };
export function Button({ variant = "primary", loading = false, disabled, children, ...props }: ButtonProps) {
  return <button className={`button button-${variant}`} disabled={disabled || loading} aria-busy={loading || undefined} {...props}>
    {loading ? <span className="spinner" aria-hidden="true" /> : null}{children}
  </button>;
}

export function Label({ children, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className="field-label" {...props}>{children}</label>;
}

type InputProps = InputHTMLAttributes<HTMLInputElement> & { error?: string };
export function Input({ error, id, ...props }: InputProps) {
  const errorId = id ? `${id}-error` : undefined;
  return <><input id={id} className="input" aria-invalid={Boolean(error)} aria-describedby={error ? errorId : undefined} {...props} />
    {error ? <span className="field-error" id={errorId}>{error}</span> : null}</>;
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className="input select" {...props} />;
}

export function Checkbox({ label, ...props }: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return <label className="checkbox"><input type="checkbox" {...props} /> <span>{label}</span></label>;
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "success" | "warning" | "danger" }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

export type TableStatus = "AVAILABLE" | "RESERVED" | "OCCUPIED" | "CLEANING" | "UNAVAILABLE";
const statusLabels: Record<TableStatus, string> = {
  AVAILABLE: "Available", RESERVED: "Reserved", OCCUPIED: "Occupied", CLEANING: "Cleaning", UNAVAILABLE: "Unavailable",
};
export function StatusLabel({ status }: { status: TableStatus }) {
  return <span className={`status status-${status.toLowerCase()}`}><span className="status-mark" aria-hidden="true" />{statusLabels[status]}</span>;
}

export function Surface({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`surface ${className}`}>{children}</section>;
}
export function Divider() { return <hr className="divider" />; }
export function Skeleton({ className = "" }: { className?: string }) { return <span className={`skeleton ${className}`} aria-hidden="true" />; }
export function Loading({ label = "Loading" }: { label?: string }) { return <span className="loading"><span className="spinner" aria-hidden="true" />{label}</span>; }
export function InlineError({ title, children }: { title: string; children: ReactNode }) {
  return <div className="inline-error" role="alert"><strong>{title}</strong><span>{children}</span></div>;
}
export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return <div className="empty-state"><span className="empty-index" aria-hidden="true">—</span><h3>{title}</h3><p>{children}</p></div>;
}
export function Dialog({ title, children, closeLabel = "Close", open = false }: { title: string; children: ReactNode; closeLabel?: string; open?: boolean }) {
  return <dialog className="dialog" aria-label={title} open={open}><div className="dialog-head"><h2>{title}</h2><form method="dialog"><button className="icon-button" aria-label={closeLabel} type="submit">×</button></form></div>{children}</dialog>;
}

export function ConnectionIndicator({ connected }: { connected: boolean }) {
  return <span className={`connection ${connected ? "is-connected" : "is-disconnected"}`} role="status">
    <span className="connection-dot" aria-hidden="true" />{connected ? "Live connection" : "Offline · refresh for updates"}
  </span>;
}

export function NavigationLink({ href, children, current = false }: { href: string; children: ReactNode; current?: boolean }) {
  return <a className={`nav-link${current ? " is-current" : ""}`} href={href} aria-current={current ? "page" : undefined}>{children}</a>;
}
