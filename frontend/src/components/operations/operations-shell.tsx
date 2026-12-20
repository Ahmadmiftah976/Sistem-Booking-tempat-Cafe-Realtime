import type { ReactNode } from "react";
import Link from "next/link";
import { OperationsNav } from "@/components/operations/operations-nav";
import type { Permissions } from "@/lib/server/workspace";

export function OperationsShell({ children, permissions }: { children: ReactNode; permissions: Permissions }) {
  return <div className="public-site"><header className="public-header ops-header"><Link className="public-wordmark" href="/" aria-label="CafeSeat home"><span>c</span> cafeseat</Link><OperationsNav permissions={permissions} /></header><main>{children}</main></div>;
}
