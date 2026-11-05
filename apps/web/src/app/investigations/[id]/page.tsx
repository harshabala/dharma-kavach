"use client";

import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  createEntity,
  extractInvestigation,
  getInvestigation,
  ingestFile,
  listClaims,
  listDocuments,
  listEntities,
  listEvidence,
  searchInvestigation,
  type Claim,
  type DocumentItem,
  type Entity,
  type EvidenceItem,
  type Investigation,
  type SearchResultItem,
} from "@/lib/api";

const ENTITY_SCHEMAS = ["Person", "Organization", "Company", "Property", "Asset"];

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <h2 className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#8a8674]">
        {title}
      </h2>
      {children}
    </div>
  );
}

function ItemList<T extends { id: string }>({
  items,
  empty,
  itemClassName = "px-3 py-2",
  render,
}: {
  items: T[];
  empty: string;
  itemClassName?: string;
  render: (item: T) => ReactNode;
}) {
  return (
    <ul className="mt-3 divide-y divide-[#2a2c24] border border-[#2a2c24] text-sm">
      {items.length === 0 ? (
        <li className="px-3 py-3 text-[#8a8674]">{empty}</li>
      ) : (
        items.map((item) => (
          <li key={item.id} className={itemClassName}>
            {render(item)}
          </li>
        ))
      )}
    </ul>
  );
}

export default function InvestigationPage() {
  const params = useParams<{ id: string }>();
  const [item, setItem] = useState<Investigation | null>(null);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [schema, setSchema] = useState("Person");
  const [extracting, setExtracting] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchType, setSearchType] = useState("all");
  const [searchResults, setSearchResults] = useState<SearchResultItem[] | null>(null);
  const [searching, setSearching] = useState(false);

  async function onSearch(event: FormEvent) {
    event.preventDefault();
    if (!params.id || !searchQuery.trim()) return;
    setSearching(true);
    try {
      const res = await searchInvestigation(params.id, searchQuery.trim(), searchType);
      setSearchResults(res.results);
    } catch {
      setError("Search failed.");
    } finally {
      setSearching(false);
    }
  }

  const load = useCallback(async () => {
    if (!params.id) return;
    try {
      const [investigation, entityRows, claimRows, evidenceRows, documentRows] =
        await Promise.all([
          getInvestigation(params.id),
          listEntities(params.id),
          listClaims(params.id),
          listEvidence(params.id),
          listDocuments(params.id),
        ]);
      setItem(investigation);
      setEntities(entityRows);
      setClaims(claimRows);
      setEvidence(evidenceRows);
      setDocuments(documentRows);
      setError(null);
    } catch {
      setError("Investigation not found or API is down.");
    }
  }, [params.id]);

  useEffect(() => {
    void load();
  }, [load]);

  async function onEntity(event: FormEvent) {
    event.preventDefault();
    if (!params.id || !name.trim()) return;
    await createEntity(params.id, { schema, canonical_name: name.trim() });
    setName("");
    await load();
  }

  async function onExtract() {
    if (!params.id) return;
    setExtracting(true);
    try {
      await extractInvestigation(params.id);
      await load();
    } finally {
      setExtracting(false);
    }
  }

  async function onFile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!params.id) return;
    const input = event.currentTarget.elements.namedItem("file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    await ingestFile(params.id, file);
    input.value = "";
    await load();
  }

  if (error) {
    return <main className="px-6 py-10 text-rust">{error}</main>;
  }
  if (!item) {
    return <main className="px-6 py-10 text-[#8a8674]">Loading…</main>;
  }

  const stats = [
    ["Status", item.status],
    ["Evidence", String(item.evidence_count)],
    ["Entities", String(item.entity_count)],
    ["Claims", String(item.claim_count)],
    ["Documents", String(documents.length)],
  ];

  return (
    <main className="mx-auto max-w-5xl px-6 py-8">
      <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#8a8674]">
        Investigation
      </p>
      <h1 className="mt-2 text-3xl font-medium">{item.name}</h1>
      {item.description && <p className="mt-2 text-sm text-[#b7b39f]">{item.description}</p>}

      <dl className="mt-8 grid grid-cols-2 gap-px bg-[#2a2c24] sm:grid-cols-5">
        {stats.map(([label, value]) => (
          <div key={label} className="bg-ink px-3 py-3">
            <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-[#8a8674]">
              {label}
            </dt>
            <dd className="mt-1 text-lg">{value}</dd>
          </div>
        ))}
      </dl>

      {/* Hybrid Search Section */}
      <section className="mt-8 border border-[#2a2c24] bg-[#141512] p-4">
        <h2 className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#8a8674]">
          Hybrid Retrieval
        </h2>
        <form onSubmit={onSearch} className="mt-3 flex flex-wrap gap-2">
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search entities, claims, evidence, or documents..."
            className="min-w-[240px] flex-1 bg-ink border border-[#2a2c24] px-3 py-2 text-sm text-[#e8e6d9]"
          />
          <select
            value={searchType}
            onChange={(e) => setSearchType(e.target.value)}
            className="bg-ink border border-[#2a2c24] px-2 py-2 text-sm text-[#b7b39f]"
          >
            <option value="all">All Types</option>
            <option value="entity">Entities</option>
            <option value="claim">Claims</option>
            <option value="document_chunk">Document Chunks</option>
          </select>
          <button
            disabled={searching || !searchQuery.trim()}
            className="bg-paper text-ink px-4 py-2 text-xs uppercase tracking-[0.14em] disabled:opacity-50 font-medium"
          >
            {searching ? "Searching..." : "Search"}
          </button>
          {searchResults !== null && (
            <button
              type="button"
              onClick={() => {
                setSearchResults(null);
                setSearchQuery("");
              }}
              className="border border-[#2a2c24] px-3 py-2 text-xs uppercase tracking-[0.14em] text-[#8a8674] hover:text-[#e8e6d9]"
            >
              Clear
            </button>
          )}
        </form>

        {searchResults !== null && (
          <div className="mt-4">
            <p className="font-mono text-[11px] text-[#8a8674]">
              {searchResults.length} {searchResults.length === 1 ? "result" : "results"} found
            </p>
            <ul className="mt-2 divide-y divide-[#2a2c24] border border-[#2a2c24] text-sm">
              {searchResults.length === 0 ? (
                <li className="px-3 py-4 text-[#8a8674]">No matches found for &quot;{searchQuery}&quot;.</li>
              ) : (
                searchResults.map((r) => (
                  <li key={r.id} className="p-3 bg-[#171914] space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="bg-[#2a2c24] px-1.5 py-0.5 font-mono text-[10px] uppercase text-[#a5a089]">
                          {r.type.replace("_", " ")}
                        </span>
                        <span className="font-medium text-[#e8e6d9]">{r.title}</span>
                      </div>
                      <span className="font-mono text-[10px] text-[#8a8674]">
                        Score {(r.score * 100).toFixed(0)}%
                      </span>
                    </div>

                    <p className="text-xs text-[#b7b39f] font-mono whitespace-pre-wrap">{r.snippet}</p>

                    {r.connected_entities && r.connected_entities.length > 0 && (
                      <div className="mt-2 pt-1 border-t border-[#23251e] flex flex-wrap gap-1.5 items-center text-[11px]">
                        <span className="text-[#8a8674] font-mono">1-Hop:</span>
                        {r.connected_entities.map((c, i) => (
                          <span key={i} className="bg-[#1f221a] px-2 py-0.5 text-[#d1ceb8]">
                            <span className="text-[#8a8674]">{c.relationship} →</span> {c.canonical_name} ({c.schema})
                          </span>
                        ))}
                      </div>
                    )}

                    {r.evidence && (
                      <div className="mt-2 pt-1 border-t border-[#23251e] text-[11px] text-[#8a8674]">
                        <span className="font-mono">Evidence Grounding:</span>{" "}
                        <span className="italic text-[#c4c0aa]">&quot;{r.evidence.quoted_span}&quot;</span>
                        {r.evidence.document_title && ` — ${r.evidence.document_title}`}
                      </div>
                    )}
                  </li>
                ))
              )}
            </ul>
          </div>
        )}
      </section>

      <section className="mt-10 grid gap-8 md:grid-cols-2">
        <Section title="Entities">
          <form onSubmit={onEntity} className="mt-3 flex gap-2">
            <select
              value={schema}
              onChange={(e) => setSchema(e.target.value)}
              className="bg-ink border border-[#2a2c24] px-2 py-2 text-sm"
            >
              {ENTITY_SCHEMAS.map((option) => (
                <option key={option}>{option}</option>
              ))}
            </select>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Canonical name"
              className="flex-1 bg-ink border border-[#2a2c24] px-3 py-2 text-sm"
            />
            <button className="bg-paper text-ink px-3 py-2 text-xs uppercase tracking-[0.14em]">
              Add
            </button>
          </form>
          <ItemList
            items={entities}
            empty="None yet."
            render={(entity) => (
              <>
                <span className="font-mono text-[10px] uppercase text-[#8a8674]">
                  {entity.schema}
                </span>{" "}
                {entity.canonical_name}
              </>
            )}
          />
        </Section>

        <Section title="Ingest">
          <form onSubmit={onFile} className="mt-3 flex gap-2">
            <input
              name="file"
              type="file"
              className="flex-1 text-sm file:mr-3 file:border-0 file:bg-[#2a2c24] file:px-3 file:py-2 file:text-paper"
            />
            <button className="bg-paper text-ink px-3 py-2 text-xs uppercase tracking-[0.14em]">
              Store
            </button>
            <button
              type="button"
              onClick={() => void onExtract()}
              disabled={extracting}
              className="border border-paper px-3 py-2 text-xs uppercase tracking-[0.14em] disabled:opacity-50"
            >
              Extract
            </button>
          </form>
          <ItemList
            items={documents}
            empty="No documents stored."
            render={(doc) => (
              <>
                {doc.title}{" "}
                <span className="font-mono text-[10px] text-[#8a8674]">
                  {doc.extraction_status} · {doc.content_hash.slice(0, 8)}
                </span>
              </>
            )}
          />
        </Section>
      </section>

      <section className="mt-10 grid gap-8 md:grid-cols-2">
        <Section title="Evidence">
          <ItemList
            items={evidence}
            empty="No evidence spans yet."
            itemClassName="px-3 py-2 italic text-[#d7d2bf]"
            render={(row) => <>“{row.quoted_span}”</>}
          />
        </Section>
        <Section title="Claims">
          <ItemList
            items={claims}
            empty="No claims yet."
            render={(row) => (
              <>
                <span className="font-mono text-[10px] uppercase text-[#8a8674]">
                  {row.claim_status}
                </span>{" "}
                {row.predicate}
                {row.value ? ` = ${row.value}` : ""}
              </>
            )}
          />
        </Section>
      </section>
    </main>
  );
}
