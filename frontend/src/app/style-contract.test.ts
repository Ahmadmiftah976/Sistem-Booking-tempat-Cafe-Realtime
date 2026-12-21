import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const appDir = resolve(process.cwd(), "src/app");
const componentsDir = resolve(process.cwd(), "src/components");
const layoutSource = readFileSync(resolve(appDir, "layout.tsx"), "utf8");
const loginPage = readFileSync(resolve(appDir, "login/page.tsx"), "utf8");
const bookingPanel = readFileSync(resolve(componentsDir, "public/booking-panel.tsx"), "utf8");
const paymentClient = readFileSync(resolve(componentsDir, "public/payment-client.tsx"), "utf8");
const globalStyles = readFileSync(resolve(appDir, "globals.css"), "utf8");
const customerStyles = readFileSync(resolve(appDir, "customer.css"), "utf8");
const authStyles = readFileSync(resolve(appDir, "auth.css"), "utf8");
const publicStyles = readFileSync(resolve(appDir, "public.css"), "utf8");
const imageStyles = readFileSync(resolve(appDir, "images.css"), "utf8");

describe("CafeSeat stylesheet contract", () => {
  it("loads font variables on html so :root --font-heading and --font-body resolve", () => {
    expect(layoutSource).toMatch(/<html[^>]*className=\{`\$\{display\.variable\}\s+\$\{interfaceFont\.variable\}`\}/);
  });

  it("self-hosts the CafeSeat variable fonts without Google Fonts requests", () => {
    expect(layoutSource).toContain('from "next/font/local"');
    expect(layoutSource).not.toContain("next/font/google");
    expect(layoutSource).toContain('src: "./fonts/newsreader-latin.woff2"');
    expect(layoutSource).toContain('src: "./fonts/schibsted-grotesk-latin.woff2"');
    expect(layoutSource).toContain('variable: "--font-display"');
    expect(layoutSource).toContain('variable: "--font-interface"');
    expect(readFileSync(resolve(appDir, "fonts/newsreader-latin.woff2")).byteLength).toBeGreaterThan(0);
    expect(readFileSync(resolve(appDir, "fonts/schibsted-grotesk-latin.woff2")).byteLength).toBeGreaterThan(0);
  });

  it("scopes foundation preview rules so they do not clobber public hero layout", () => {
    expect(globalStyles).toContain(".preview-page .margin-note");
    expect(globalStyles).toContain(".preview-page .eyebrow");
    expect(globalStyles).not.toMatch(/^\.margin-note\s*\{/m);
  });

  it("loads the customer stylesheet and styles account, booking, and flow alerts", () => {
    expect(globalStyles).toContain('@import "./customer.css";');
    for (const selector of [".account-page", ".account-actions", ".customer-flow-page", ".booking-history", ".booking-panel", ".booking-detail", ".payment-card"]) {
      expect(customerStyles).toContain(selector);
    }
    expect(customerStyles).toContain('.account-page [role="alert"]');
  });

  it("keeps customer forms and operational navigation visible and styled on mobile", () => {
    expect(authStyles).toContain(".auth-form");
    expect(authStyles).toContain(".auth-submit");
    expect(publicStyles).toContain(".ops-nav");
    expect(publicStyles).toContain(".ops-page");
    expect(publicStyles).toContain(".public-header nav:not(.ops-nav){display:none}");
    for (const state of [".available", ".reserved", ".occupied", ".cleaning", ".unavailable"]) {
      expect(publicStyles).toContain(`.ops-status${state}`);
    }
  });

  it("contains no mojibake characters or brand casing typos in customer flows", () => {
    for (const source of [loginPage, bookingPanel, paymentClient]) {
      expect(source).not.toContain("â€");
      expect(source).not.toContain("Â·");
      expect(source).not.toContain("CAFeseat");
    }
  });

  it("provides tablet and mobile reflow rules for booking controls and history", () => {
    expect(customerStyles).toContain("@media (max-width: 1024px)");
    expect(customerStyles).toContain("@media (max-width: 900px)");
    expect(customerStyles).toContain("@media (max-width: 600px)");
    expect(customerStyles).toMatch(/@media \(max-width: 600px\)[\s\S]*?\.booking-fields\s*\{[^}]*grid-template-columns: minmax\(0, 1fr\)/);
    expect(customerStyles).toMatch(/@media \(max-width: 600px\)[\s\S]*?\.booking-history > article\s*\{[^}]*grid-template-columns: minmax\(0, 1fr\)/);
  });

  it("loads the supplied local cafe photographs with cover crops", () => {
    expect(globalStyles).toContain('@import "./images.css";');
    for (const image of ["cafe-window-light.jpeg", "cafe-counter-evening.jpeg", "cafe-interior-warm.jpeg"]) {
      expect(imageStyles).toContain(`/images/${image}`);
      expect(readFileSync(resolve(process.cwd(), "public/images", image)).byteLength).toBeGreaterThan(0);
    }
    expect(imageStyles).toContain("background-size: cover");
    expect(imageStyles).toMatch(/\.branch-photo\s*\{[^}]*url\("\/images\/cafe-interior-warm\.jpeg"\)/);
  });
});
