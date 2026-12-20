import Link from "next/link";
import { SiteHeader } from "@/components/public/site-header";
import { CsrDirectory } from "@/components/public/csr-directory";

export const dynamic = "force-dynamic";

export default function CsrPage() {
  return (
    <div className="public-site">
      <SiteHeader />
      <main className="discovery-page">
        <div className="discovery-intro">
          <p className="eyebrow"><span className="eyebrow-rule" /> CLIENT-SIDE RENDERING</p>
          <h1>Directory,<br /><em>loaded in browser.</em></h1>
          <p>
            Initial HTML is sent first, then your browser fetches active branches from the REST API.{" "}
            <Link href="/ssr">Compare with SSR →</Link>
          </p>
        </div>
        <CsrDirectory />
      </main>
      <footer className="public-footer">
        <span>CAFESEAT · CSR COMPARISON</span>
        <span>Materi 10 · CSR vs SSR</span>
      </footer>
    </div>
  );
}
