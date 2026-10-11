import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dharma Kavach",
  description: "Evidence-first investigative intelligence",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <div className="border-b border-[#2a2c24] px-6 py-3 flex items-baseline justify-between">
          <a href="/" className="tracking-[0.22em] text-xs uppercase text-paper">
            Dharma Kavach
          </a>
          <span className="font-mono text-[11px] text-[#8a8674]">
            evidence → claim → finding
          </span>
        </div>
        {children}
      </body>
    </html>
  );
}
