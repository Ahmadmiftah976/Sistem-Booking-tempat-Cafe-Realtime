import type { Metadata } from "next";
import { Newsreader, Schibsted_Grotesk } from "next/font/google";
import "./globals.css";

const display = Newsreader({ subsets: ["latin"], variable: "--font-display", display: "swap" });
const interfaceFont = Schibsted_Grotesk({ subsets: ["latin"], variable: "--font-interface", display: "swap" });

export const metadata: Metadata = {
  title: { default: "CafeSeat · Foundation", template: "%s · CafeSeat" },
  description: "CafeSeat frontend design system preview.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" className={`${display.variable} ${interfaceFont.variable}`}><body>{children}</body></html>;
}
