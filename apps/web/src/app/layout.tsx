import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dharma Kavach — Investigative Intelligence Ledger",
  description: "Evidence-first, deterministic anti-corruption intelligence workspace",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-ink text-paper antialiased">
        <header className="border-b border-[#262922] bg-[#12130f]/80 px-6 py-3.5 backdrop-blur-sm">
          <div className="mx-auto flex max-w-6xl items-baseline justify-between">
            <Link
              href="/"
              className="text-xs font-semibold uppercase tracking-[0.22em] text-[#e8e6dc] transition-opacity hover:opacity-80"
            >
              Dharma Kavach
            </Link>
            <span className="font-mono text-[11px] uppercase tracking-wider text-[#8a8674]">
              evidence → claim → finding
            </span>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
