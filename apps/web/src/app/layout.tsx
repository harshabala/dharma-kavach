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
      <body className="min-h-screen bg-canvas text-ink antialiased">
        <header className="border-b border-hairline bg-canvas px-6 h-16 flex items-center">
          <div className="mx-auto flex w-full max-w-6xl items-center justify-between">
            <Link
              href="/"
              className="flex items-center gap-2.5 text-sm font-medium tracking-tight text-ink transition-opacity hover:opacity-80"
            >
              <span className="h-2.5 w-2.5 rounded-full bg-primary" />
              <span className="font-semibold tracking-[-0.02em]">Dharma Kavach</span>
              <span className="rounded-md bg-surface-strong px-2 py-0.5 font-mono text-[11px] text-muted">
                v1.0
              </span>
            </Link>
            <div className="flex items-center gap-4">
              <span className="font-mono text-xs text-muted">
                evidence → claim → finding
              </span>
            </div>
          </div>
        </header>
        {children}
      </body>
    </html>
  );
}
