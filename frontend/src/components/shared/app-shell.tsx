import type { ReactNode } from "react";
import Link from "next/link";
import { ConnectionIndicator, NavigationLink } from "@/components/ui";

export function AppShell({ children }: { children: ReactNode }) {
  return <div className="app-frame">
    <header className="topbar">
      <Link className="wordmark" href="/" aria-label="CafeSeat home"><span className="wordmark-mark">C</span>CafeSeat</Link>
      <nav className="topnav" aria-label="Preview navigation">
        <NavigationLink href="/design-system" current>Foundation</NavigationLink>
      </nav>
      <ConnectionIndicator connected={false} />
    </header>
    <main id="main-content">{children}</main>
    <footer className="footer"><span>CAFESEAT · FOUNDATION PREVIEW</span><span>Availability is always confirmed by the server.</span></footer>
  </div>;
}
