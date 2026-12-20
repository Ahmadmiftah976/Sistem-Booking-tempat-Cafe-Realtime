"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMemo } from "react";
import type { BranchResponse } from "@/lib/api/contracts";
type Item = BranchResponse & { organizationName: string };
export function DiscoveryResults({ items }: { items: Item[] }) {
  const params = useSearchParams(); const query = params.get("q")?.trim() ?? "";
  const results = useMemo(() => { const needle = query.toLocaleLowerCase(); return items.filter((item) => !needle || `${item.name} ${item.address} ${item.organizationName}`.toLocaleLowerCase().includes(needle)); }, [items, query]);
  return <><div className="discovery-controls"><label htmlFor="directory-search">Search the complete active directory</label><form action="/cafes" method="get"><input id="directory-search" name="q" defaultValue={query} placeholder="Cafe, neighborhood, or address"/><button type="submit">Search <span aria-hidden="true">→</span></button></form><span>{results.length} / {items.length} branches</span></div>{results.length ? <div className="directory-list">{results.map((item, index) => <article className="directory-row" key={item.id}><span className="row-number">{String(index + 1).padStart(2, "0")}</span><div><span className="org-name">{item.organizationName}</span><h2>{item.name}</h2><p>{item.address}</p></div><span className="directory-zone">{item.timezone}</span><Link className="row-arrow" href={`/cafes/${item.id}`} aria-label={`View ${item.name}`}>↗</Link></article>)}</div> : <section className="directory-empty"><span className="empty-index">—</span><h2>No matching cafes.</h2><p>Try a different cafe name, organization, or address.</p><Link className="text-action" href="/cafes">Clear search <span aria-hidden="true">↗</span></Link></section>}</>;
}
