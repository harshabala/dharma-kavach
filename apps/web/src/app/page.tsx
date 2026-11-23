"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { createInvestigation, listInvestigations, type Investigation } from "@/lib/api";

const ROW_STAGGER_MS = 36;

function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export default function HomePage() {
  const [items, setItems] = useState<Investigation[]>([]);
  const [listState, setListState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [busy, setBusy] = useState(false);
  const [caseCount, setCaseCount] = useState(0);
  const [listInView, setListInView] = useState(false);
  const counted = useRef(false);
  const listRef = useRef<HTMLDivElement>(null);
  const revealRows = listInView && items.length > 0;

  async function refresh() {
    try {
      const next = await listInvestigations();
      setItems(next);
      setError(null);
      setListState("ready");
      if (prefersReducedMotion() || counted.current) {
        setCaseCount(next.length);
        if (next.length > 0) counted.current = true;
      }
    } catch {
      setListState((current) => (current === "ready" ? "ready" : "error"));
      setError("API unreachable. Verify that the FastAPI backend is running on http://localhost:8000.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  useEffect(() => {
    const node = listRef.current;
    if (!node) return;
    if (prefersReducedMotion()) {
      setListInView(true);
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting) {
          setListInView(true);
          observer.disconnect();
        }
      },
      { threshold: 0.05 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const showFinal = () => {
      counted.current = items.length > 0 || counted.current;
      setCaseCount(items.length);
      setListInView(true);
    };
    if (media.matches) {
      showFinal();
      return;
    }
    const onChange = () => {
      if (media.matches) showFinal();
    };
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, [items.length]);

  useEffect(() => {
    if (prefersReducedMotion() || counted.current || items.length === 0) {
      if (prefersReducedMotion() || counted.current) setCaseCount(items.length);
      if (items.length > 0) counted.current = true;
      return;
    }
    const target = items.length;
    const start = performance.now();
    let frame = 0;
    setCaseCount(0);
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / 480);
      const eased = 1 - (1 - progress) * (1 - progress);
      setCaseCount(Math.round(eased * target));
      if (progress < 1) {
        frame = requestAnimationFrame(tick);
        return;
      }
      counted.current = true;
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [items.length]);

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
          <span className="font-mono text-xs tabular-nums text-muted">
            {listState === "ready"
              ? `${caseCount} ${caseCount === 1 ? "case active" : "cases active"}`
              : listState === "error"
                ? "Cases unavailable"
                : "Loading cases…"}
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
      <div
        ref={listRef}
        className={`case-list overflow-hidden rounded-lg border border-hairline bg-surface-card${revealRows ? " is-shown" : ""}`}
      >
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
              {listState === "loading" ? (
                <tr>
                  <td colSpan={6} className="px-5 py-14 text-center text-muted">
                    Loading dossiers…
                  </td>
                </tr>
              ) : listState === "error" && items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-14 text-center text-muted">
                    The dossier list did not load.
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-14 text-center text-muted">
                    No active investigative dossiers. Enter a title above to begin.
                  </td>
                </tr>
              ) : (
                items.map((item, index) => (
                  <tr
                    key={item.id}
                    className={`case-row transition-colors hover:bg-canvas-soft/80${revealRows ? " is-entering" : ""}`}
                    style={revealRows ? { animationDelay: `${index * ROW_STAGGER_MS}ms` } : undefined}
                  >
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
