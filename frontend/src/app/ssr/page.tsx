import Link from "next/link";
import { SiteHeader } from "@/components/public/site-header";
import { getBranches, getOrganizations } from "@/lib/api/public";
import { ApiError } from "@/lib/api/errors";

export const dynamic = "force-dynamic";

async function loadDirectory() {
  try {
    const [branches, organizations] = await Promise.all([getBranches(), getOrganizations()]);
    const orgs = new Map(organizations.filter((org) => org.is_active).map((org) => [org.id, org.name]));
    const items = branches
      .filter((branch) => branch.is_active)
      .map((branch) => ({ ...branch, organizationName: orgs.get(branch.organization_id) ?? "" }));
    return { items, error: null, fetchedAt: new Date().toISOString() };
  } catch (error) {
    return {
      items: null,
      error: error instanceof ApiError ? error.message : "Cafe listings could not be loaded.",
      fetchedAt: null,
    };
  }
}

export default async function SsrPage() {
  const { items, error, fetchedAt } = await loadDirectory();
  return (
    <div className="public-site">
      <SiteHeader />
      <main className="discovery-page">
        <div className="discovery-intro">
          <p className="eyebrow"><span className="eyebrow-rule" /> SERVER-SIDE RENDERING</p>
          <h1>Directory,<br /><em>rendered on server.</em></h1>
          <p>
            The server fetches active branches before sending HTML so directory data arrives on first response.{" "}
            <Link href="/csr">Compare with CSR →</Link>
          </p>
        </div>
        {items ? (
          <>
            <p className="ops-meta">
              Mode: <strong>SSR</strong> · {items.length} active branches · rendered at{" "}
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
        ) : (
          <section className="public-error" role="alert">
            <span className="empty-index">!</span>
            <h2>Directory could not be loaded.</h2>
            <p>{error}</p>
          </section>
        )}
      </main>
      <footer className="public-footer">
        <span>CAFESEAT · SSR COMPARISON</span>
        <span>Materi 10 · CSR vs SSR</span>
      </footer>
    </div>
  );
}
