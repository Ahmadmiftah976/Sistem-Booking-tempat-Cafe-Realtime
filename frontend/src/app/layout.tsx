import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

const display = localFont({
  src: "./fonts/newsreader-latin.woff2",
  variable: "--font-display",
  display: "swap",
  weight: "200 800",
  style: "normal",
});
const interfaceFont = localFont({
  src: "./fonts/schibsted-grotesk-latin.woff2",
  variable: "--font-interface",
  display: "swap",
  weight: "400 900",
  style: "normal",
});

export const metadata: Metadata = {
  title: { default: "CafeSeat · Foundation", template: "%s · CafeSeat" },
  description: "CafeSeat frontend design system preview.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" className={`${display.variable} ${interfaceFont.variable}`}><body>{children}</body></html>;
}
