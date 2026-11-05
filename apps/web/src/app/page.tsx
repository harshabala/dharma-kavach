"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { createInvestigation, listInvestigations, type Investigation } from "@/lib/api";

export default function HomePage() {
  const [items, setItems] = useState<Investigation[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [busy, setBusy] = useState(false);

  async function refresh() {
    try {
      setItems(await listInvestigations());
      setError(null);
    } catch {
      setError("API unreachable. Verify that the FastAPI backend is running on http://localhost:8000.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    try {
      await createInvestigation({
        name: name.trim(),
        target_entities: target.trim() ? [target.trim()] : [],
      });
      setName("");
      setTarget("");
      await refresh();
    } catch {
      setError("Could not open dossier. Check server connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-6xl px-6 py-10">
      <header className="mb-8 border-b border-[#262922] pb-6">
        <div className="flex flex-col gap-2 md:flex-row md:items-baseline md:justify-between">
          <div>
            <h1 className="text-3xl font-medium tracking-tight text-[#e8e6dc]">Investigations</h1>
            <p className="mt-2 max-w-2xl text-sm text-[#8a8674]">
              Deterministic anti-corruption ledger workspace. Every assertion must be grounded in an immutable evidence span.
            </p>
          </div>
          <span className="font-mono text-xs text-[#8a8674]">
            {items.length} {items.length === 1 ? "case active" : "cases active"}
          </span>
        </div>
      </header>

      {/* New Investigation Form */}
      <form
        onSubmit={onSubmit}
        className="mb-8 border border-[#262922] bg-[#12130f] p-4 transition-colors"
      >
        <div className="mb-3">
          <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#8a8674]">
            Open New Dossier
          </span>
        </div>
        <div className="grid gap-3 md:grid-cols-[1.5fr_1.5fr_auto]">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Investigation dossier title (e.g. Arun Kumar Asset Trail)"
            className="border border-[#262922] bg-[#0b0c09] px-3.5 py-2.5 text-sm text-[#e8e6dc] outline-none placeholder:text-[#5a5749] focus:border-[#b8543f]"
          />
          <input
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            placeholder="Target individual, company CIN, or property"
            className="border border-[#262922] bg-[#0b0c09] px-3.5 py-2.5 text-sm text-[#e8e6dc] outline-none placeholder:text-[#5a5749] focus:border-[#b8543f]"
          />
          <button
            type="submit"
            disabled={busy || !name.trim()}
            className="border border-[#e8e6dc] bg-[#e8e6dc] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#0b0c09] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {busy ? "Opening…" : "Open Dossier"}
          </button>
        </div>
      </form>

      {error && (
        <div className="mb-6 border border-[#b8543f]/40 bg-[#12130f] p-3 text-sm text-[#b8543f]">
          {error}
        </div>
      )}

      {/* Active Investigations Table */}
      <div className="border border-[#262922] bg-[#0b0c09]">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[#262922] bg-[#12130f] font-mono text-[11px] uppercase tracking-[0.14em] text-[#8a8674]">
              <tr>
                <th className="px-4 py-3">Dossier Name</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Target Scope</th>
                <th className="px-4 py-3 text-right">Evidence Spans</th>
                <th className="px-4 py-3 text-right">Entities</th>
                <th className="px-4 py-3 text-right">Claims</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#262922]">
              {items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center text-[#8a8674]">
                    No active investigative dossiers. Enter a title above to begin.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.id} className="transition-colors hover:bg-[#12130f]/60">
                    <td className="px-4 py-3.5">
                      <Link
                        href={`/investigations/${item.id}`}
                        className="font-medium text-[#e8e6dc] underline decoration-[#262922] underline-offset-4 hover:decoration-[#e8e6dc]"
                      >
                        {item.name}
                      </Link>
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="inline-block border border-[#262922] bg-[#12130f] px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider text-[#e8e6dc]">
                        {item.status}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-[#8a8674]">
                      {item.target_entities && item.target_entities.length > 0
                        ? item.target_entities.join(", ")
                        : "—"}
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono text-[#e8e6dc]">
                      {item.evidence_count}
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono text-[#e8e6dc]">
                      {item.entity_count}
                    </td>
                    <td className="px-4 py-3.5 text-right font-mono text-[#e8e6dc]">
                      {item.claim_count}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </main>
  );
}
