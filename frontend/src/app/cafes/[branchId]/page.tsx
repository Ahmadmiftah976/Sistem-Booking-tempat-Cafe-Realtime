import Link from "next/link";
import { notFound } from "next/navigation";
import { SiteHeader } from "@/components/public/site-header";
import { getBranch, getMenus, getOrganizations } from "@/lib/api/public";
import { ApiError } from "@/lib/api/errors";
import { BookingPanel } from "@/components/public/booking-panel";
export const dynamic = "force-dynamic";
export default async function BranchPage({ params }: { params: Promise<{ branchId: string }> }) {
 const { branchId } = await params; let branch;
 try { branch = await getBranch(branchId); } catch (error) { if (error instanceof ApiError && error.status === 404) notFound(); throw error; }
 if (!branch.is_active) notFound();
 const [menus, organizations] = await Promise.all([getMenus(branchId), getOrganizations()]);
 const organization = organizations.find((item) => item.id === branch.organization_id && item.is_active);
 return <div className="public-site"><SiteHeader/><main className="branch-page"><Link className="back-link" href="/cafes">← All cafes</Link><section className="branch-hero"><div><p className="eyebrow"><span className="eyebrow-rule"/> {organization?.name ?? "CAFESEAT DIRECTORY"}</p><h1>{branch.name.split(" ").slice(0,-1).join(" ")}<br/><em>{branch.name.split(" ").slice(-1)}</em></h1><p className="branch-address">{branch.address}</p><p className="branch-zone">LOCAL TIME · {branch.timezone}</p></div><div className="branch-photo" aria-hidden="true"/></section><section className="menu-section"><div className="section-kicker"><span>ON THE MENU</span><span>{menus.length.toString().padStart(2,"0")} ITEMS</span></div><div className="menu-heading"><h2>Good things,<br/><em>made here.</em></h2><p>Menu and prices provided by this branch.</p></div>{menus.length ? <div className="menu-list">{menus.map((menu,index)=><article className="menu-row" key={menu.id}><span className="row-number">{String(index+1).padStart(2,"0")}</span><div><h3>{menu.name}</h3>{menu.description&&<p>{menu.description}</p>}</div><span className="menu-price">{new Intl.NumberFormat("id-ID",{style:"currency",currency:"IDR",maximumFractionDigits:0}).format(Number(menu.price))}</span></article>)}</div> : <p className="api-note">No available menu items are listed for this branch.</p>}</section><BookingPanel branchId={branchId} timezone={branch.timezone} menus={menus}/></main><footer className="public-footer"><Link className="public-wordmark" href="/"><span>c</span> cafeseat</Link><span>© CafeSeat · Cafe discovery</span></footer></div>;
}
