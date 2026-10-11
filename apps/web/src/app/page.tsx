"use client";

import { FormEvent, useEffect, useState } from "react";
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
      setError("API unreachable. Is the FastAPI service running on :8000?");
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
      setError("Could not create investigation.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-5xl px-6 py-8">
      <header className="mb-8">
        <h1 className="text-3xl font-medium tracking-tight">Investigations</h1>
        <p className="mt-2 max-w-2xl text-sm text-[#b7b39f]">
          Local workspace. Nothing here is a fact until it is backed by a stored evidence span.
        </p>
      </header>

      <form
        onSubmit={onSubmit}
        className="mb-10 grid gap-3 border border-[#2a2c24] bg-[#12130f] p-4 md:grid-cols-[1fr_1fr_auto]"
      >
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Investigation name"
          className="bg-ink border border-[#2a2c24] px-3 py-2 text-sm outline-none focus:border-rust"
        />
        <input
          value={target}
          onChange={(e) => setTarget(e.target.value)}
          placeholder="Target (person, company, question)"
          className="bg-ink border border-[#2a2c24] px-3 py-2 text-sm outline-none focus:border-rust"
        />
        <button
          type="submit"
          disabled={busy}
          className="bg-paper text-ink px-4 py-2 text-xs uppercase tracking-[0.16em] disabled:opacity-50"
        >
          Open
        </button>
      </form>

      {error && <p className="mb-4 text-sm text-rust">{error}</p>}

      <div className="overflow-x-auto border border-[#2a2c24]">
        <table className="w-full text-left text-sm">
          <thead className="bg-[#12130f] font-mono text-[11px] uppercase tracking-[0.14em] text-[#8a8674]">
            <tr>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Target</th>
              <th className="px-3 py-2">Evidence</th>
              <th className="px-3 py-2">Entities</th>
              <th className="px-3 py-2">Claims</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 && (
              <tr>
                <td colSpan={6} className="px-3 py-8 text-center text-[#8a8674]">
                  No investigations yet.
                </td>
              </tr>
            )}
            {items.map((item) => (
              <tr key={item.id} className="border-t border-[#2a2c24] hover:bg-[#12130f]">
                <td className="px-3 py-3">
                  <a href={`/investigations/${item.id}`} className="hover:text-paper">
                    {item.name}
                  </a>
                </td>
                <td className="px-3 py-3 font-mono text-xs">{item.status}</td>
                <td className="px-3 py-3 text-[#b7b39f]">
                  {item.target_entities.join(", ") || "—"}
                </td>
                <td className="px-3 py-3 font-mono">{item.evidence_count}</td>
                <td className="px-3 py-3 font-mono">{item.entity_count}</td>
                <td className="px-3 py-3 font-mono">{item.claim_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  );
}
