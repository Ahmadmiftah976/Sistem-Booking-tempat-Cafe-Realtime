import { DiscoveryResults } from "@/components/public/discovery-results";
import { SiteHeader } from "@/components/public/site-header";
import { SearchForm } from "@/components/public/search-form";
import { getBranches, getOrganizations } from "@/lib/api/public";
import { ApiError } from "@/lib/api/errors";
import { RetryButton } from "@/components/public/retry-button";

export const dynamic = "force-dynamic";
async function loadDirectory() {
  try {
    const [branches, organizations] = await Promise.all([getBranches(), getOrganizations()]);
    const orgs = new Map(organizations.filter((org) => org.is_active).map((org) => [org.id, org.name]));
    const items = branches.filter((branch) => branch.is_active).map((branch) => ({ ...branch, organizationName: orgs.get(branch.organization_id) ?? "" }));
    return { items, error: null };
  } catch (error) {
    return { items: null, error: error instanceof ApiError ? error.message : "Cafe listings could not be loaded." };
  }
}
export default async function CafesPage() {
 const { items, error } = await loadDirectory();
 return <div className="public-site"><SiteHeader /><main className="discovery-page"><div className="discovery-intro"><p className="eyebrow"><span className="eyebrow-rule" /> THE DIRECTORY</p><h1>A place for<br /><em>your kind of day.</em></h1><p>{items ? `Explore ${items.length} active ${items.length === 1 ? "branch" : "branches"} in the CafeSeat directory.` : "We couldn’t reach the cafe directory."}</p></div>{items ? <DiscoveryResults items={items} /> : <><SearchForm /><section className="public-error" role="alert"><span className="empty-index">!</span><h2>Listings are taking a pause.</h2><p>{error}</p><RetryButton /></section></>}</main><footer className="public-footer"><span>CAFESEAT · THE DIRECTORY</span><span>Directory data supplied by CafeSeat.</span></footer></div>;
}
