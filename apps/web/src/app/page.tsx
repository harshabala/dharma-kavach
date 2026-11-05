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
    <main className="mx-auto max-w-6xl px-6 py-12">
      <header className="mb-10 border-b border-hairline pb-8">
        <div className="flex flex-col gap-3 md:flex-row md:items-baseline md:justify-between">
          <div>
            <h1 className="text-3xl font-normal tracking-[-0.03em] text-ink">
              Investigations
            </h1>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-body">
              Deterministic anti-corruption ledger workspace. Every assertion must be grounded in an immutable evidence span.
            </p>
          </div>
          <span className="font-mono text-xs text-muted">
            {items.length} {items.length === 1 ? "case active" : "cases active"}
          </span>
        </div>
      </header>

      {/* New Investigation Form */}
      <form
        onSubmit={onSubmit}
        className="mb-10 rounded-lg border border-hairline bg-surface-card p-5 transition-colors"
      >
        <div className="mb-3.5 flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-primary" />
          <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-muted">
            Open New Dossier
          </span>
        </div>
        <div className="grid gap-3 md:grid-cols-[1.5fr_1.5fr_auto]">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Investigation dossier title (e.g. Arun Kumar Asset Trail)"
            className="rounded-md border border-hairline bg-canvas-soft px-3.5 py-2.5 text-sm text-ink outline-none placeholder:text-muted focus:border-primary focus:bg-surface-card transition-colors"
          />
          <input
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            placeholder="Target individual, company CIN, or property"
            className="rounded-md border border-hairline bg-canvas-soft px-3.5 py-2.5 text-sm text-ink outline-none placeholder:text-muted focus:border-primary focus:bg-surface-card transition-colors"
          />
          <button
            type="submit"
            disabled={busy || !name.trim()}
            className="rounded-md bg-primary hover:bg-primary-active px-5 py-2.5 text-xs font-medium tracking-[0.04em] uppercase text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? "Opening…" : "Open Dossier"}
          </button>
        </div>
      </form>

      {error && (
        <div className="mb-6 rounded-md border border-semantic-error/30 bg-semantic-error/10 p-3.5 text-xs text-semantic-error">
          {error}
        </div>
      )}

      {/* Active Investigations Table */}
      <div className="overflow-hidden rounded-lg border border-hairline bg-surface-card">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-hairline bg-canvas-soft font-mono text-[11px] uppercase tracking-[0.08em] text-muted">
              <tr>
                <th className="px-5 py-3.5">Dossier Name</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5">Target Scope</th>
                <th className="px-5 py-3.5 text-right">Evidence Spans</th>
                <th className="px-5 py-3.5 text-right">Entities</th>
                <th className="px-5 py-3.5 text-right">Claims</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-14 text-center text-muted">
                    No active investigative dossiers. Enter a title above to begin.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.id} className="transition-colors hover:bg-canvas-soft/80">
                    <td className="px-5 py-4">
                      <Link
                        href={`/investigations/${item.id}`}
                        className="font-medium text-ink hover:text-primary transition-colors"
                      >
                        {item.name}
                      </Link>
                    </td>
                    <td className="px-5 py-4">
                      <span className="inline-block rounded-pill border border-hairline bg-surface-strong px-2.5 py-0.5 font-mono text-[11px] uppercase tracking-wider text-ink">
                        {item.status}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-body text-xs">
                      {item.target_entities && item.target_entities.length > 0
                        ? item.target_entities.join(", ")
                        : "—"}
                    </td>
                    <td className="px-5 py-4 text-right font-mono text-body text-xs">
                      {item.evidence_count}
                    </td>
                    <td className="px-5 py-4 text-right font-mono text-body text-xs">
                      {item.entity_count}
                    </td>
                    <td className="px-5 py-4 text-right font-mono text-body text-xs">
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
