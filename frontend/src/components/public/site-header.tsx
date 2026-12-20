import Link from "next/link";
import { proxyApi, readSession } from "@/lib/server/session";
import type { Permissions } from "@/lib/server/workspace";

export async function SiteHeader() {
  let isSignedIn = false;
  let isOwner = false;
  let isStaff = false;
  try {
    const session = await readSession();
    if (session) {
      isSignedIn = true;
      const perms = await proxyApi<Permissions>("/api/v1/me/permissions", session.token).catch(() => null);
      if (perms?.response.ok && perms.data) {
        isOwner = perms.data.owned_organizations.length > 0;
        isStaff = Object.keys(perms.data.branch_roles).length > 0 || perms.data.owned_branches.length > 0;
      }
    }
  } catch {
    isSignedIn = false;
  }

  return (
    <header className="public-header">
      <Link className="public-wordmark" href="/" aria-label="CafeSeat home">
        <span>c</span> cafeseat
      </Link>
      <nav aria-label="Main navigation">
        <Link href="/cafes">Find a cafe</Link>
        <Link href="/#how-it-works">How it works</Link>
        <Link href="/csr">CSR</Link>
        <Link href="/ssr">SSR</Link>
        {isOwner && <Link href="/owner/dashboard">Owner dashboard</Link>}
        {!isOwner && isStaff && <Link href="/staff/monitoring">Monitoring</Link>}
      </nav>
      <div className="header-actions">
        {isSignedIn ? (
          <Link className="header-action" href={isOwner ? "/owner/dashboard" : "/account"}>
            {isOwner ? "Dashboard" : "My account"} <span aria-hidden="true">↗</span>
          </Link>
        ) : (
          <>
            <Link className="header-signin" href="/login">Sign in</Link>
            <Link className="header-action" href="/cafes">
              Explore cafes <span aria-hidden="true">↗</span>
            </Link>
          </>
        )}
      </div>
    </header>
  );
}
