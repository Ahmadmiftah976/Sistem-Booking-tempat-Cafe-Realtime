import { AppShell } from "@/components/shared/app-shell";
import { notFound } from "next/navigation";
import { Badge, Button, Checkbox, ConnectionIndicator, Dialog, Divider, EmptyState, InlineError, Input, Label, Loading, Select, Skeleton, StatusLabel, Surface } from "@/components/ui";

export const metadata = { title: "Design system preview" };

export default function DesignSystemPage() {
  if (process.env.NODE_ENV === "production") notFound();
  return <AppShell><div className="preview-page">
    <aside className="margin-note"><span>FOUNDATION / 01</span><p>A calm timetable for choosing where the day happens.</p></aside>
    <header className="preview-intro">
      <p className="eyebrow">DESIGN SYSTEM · PHASE 2</p>
      <h1>Make room<br /><em>for the moment.</em></h1>
      <p className="lede">A warm, precise interface foundation for cafe availability and branch operations.</p>
      <div className="intro-meta"><span>Warm editorial</span><span className="meta-rule" /><span>Server-led data</span></div>
    </header>

    <section className="preview-section"><div className="section-heading"><span>01</span><h2>Type & surfaces</h2></div>
      <div className="type-grid"><Surface className="type-specimen"><p className="eyebrow">DISPLAY / NEWSREADER</p><p className="type-display">Time well<br />spent.</p><p className="muted">Editorial type gives the product a hospitable voice.</p></Surface>
        <Surface className="type-specimen"><p className="eyebrow">INTERFACE / SCHIBSTED</p><h3>Useful details, clearly arranged</h3><p>Branch details, times, capacities and current states stay legible in a compact operational view.</p><p className="numeric">10:30 — 12:00&nbsp;&nbsp; · &nbsp;&nbsp;04 guests</p></Surface></div>
      <div className="swatches"><div className="swatch paper"><b>Paper</b><code>--surface</code></div><div className="swatch ink"><b>Graphite</b><code>--ink</code></div><div className="swatch brand"><b>Canopy</b><code>--brand</code></div><div className="swatch accent"><b>Apricot</b><code>--accent</code></div></div>
    </section>

    <section className="preview-section"><div className="section-heading"><span>02</span><h2>Actions & fields</h2></div>
      <Surface><div className="component-row"><Button>Check availability</Button><Button variant="secondary">Secondary action</Button><Button variant="quiet">Quiet action</Button><Button variant="danger">Remove item</Button><Button loading>Saving</Button><Button disabled>Unavailable</Button></div><Divider />
        <div className="form-grid"><div><Label htmlFor="branch">Branch <span>(required)</span></Label><Select id="branch" defaultValue="central"><option value="central">Central Market</option><option value="harbor">Harbour Road</option></Select></div>
          <div><Label htmlFor="guests">Guests</Label><Input id="guests" type="number" min="1" defaultValue="2" /></div><div><Label htmlFor="email">Email</Label><Input id="email" type="email" placeholder="name@example.com" /></div>
          <div><Label htmlFor="error-field">Validation example</Label><Input id="error-field" aria-invalid="true" defaultValue="not-an-email" error="Enter a valid email address." /></div></div>
        <Checkbox label="Remember this branch on this device" /><div className="component-row component-row-small"><Badge>Draft</Badge><Badge tone="success">Confirmed</Badge><Badge tone="warning">Pending payment</Badge><Badge tone="danger">Expired</Badge><ConnectionIndicator connected /><ConnectionIndicator connected={false} /></div>
      </Surface>
    </section>

    <section className="preview-section"><div className="section-heading"><span>03</span><h2>Table states</h2></div>
      <Surface className="status-board"><div className="board-head"><span>TABLE</span><span>CAPACITY</span><span>STATUS</span><span>WINDOW</span></div>
        {[ ["A—01", "02", "AVAILABLE", "10:30 – 12:00"], ["A—02", "04", "RESERVED", "10:30 – 12:00"], ["B—01", "06", "OCCUPIED", "In use"], ["B—02", "04", "CLEANING", "Not bookable"], ["C—01", "02", "UNAVAILABLE", "Maintenance"] ].map(([table, capacity, status, window]) => <div className="board-row" key={table}><strong>{table}</strong><span className="numeric">{capacity}</span><StatusLabel status={status as "AVAILABLE" | "RESERVED" | "OCCUPIED" | "CLEANING" | "UNAVAILABLE"} /><span className="muted">{window}</span></div>)}
      </Surface><p className="caption">Availability is derived for a selected slot. Pending payment does not reserve a table.</p>
    </section>

    <section className="preview-section"><div className="section-heading"><span>04</span><h2>System states</h2></div>
      <div className="state-grid"><Surface><p className="eyebrow">LOADING</p><div className="skeleton-stack"><Skeleton className="skeleton-long" /><Skeleton /><Skeleton className="skeleton-short" /></div><Loading label="Fetching availability" /></Surface>
        <Surface><p className="eyebrow">EMPTY</p><EmptyState title="No tables for this time">Try another time or a nearby branch to see what is available.</EmptyState></Surface>
        <Surface><p className="eyebrow">ERROR</p><InlineError title="Availability did not load">Your last view may be out of date. Refresh before choosing a table.</InlineError></Surface></div>
    </section>

    <section className="preview-section"><div className="section-heading"><span>05</span><h2>Keyboard, dialog & focus</h2></div><div className="state-grid"><Surface className="focus-sample"><p>Tab through these controls. Focus is shown with a two-layer ring against paper and brand surfaces.</p><Button>Focused action example</Button><a href="#main-content">Underlined text link</a></Surface><Surface><Dialog title="Confirm action preview" open><p>This is a static dialog primitive preview. Product actions are not connected in Phase 2.</p><Button variant="secondary">Keep reviewing</Button></Dialog></Surface></div></section>
  </div></AppShell>;
}
