"use client";

import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  createEntity,
  extractInvestigation,
  getContradictions,
  getFinancialReconciliation,
  getGraph,
  getInvestigation,
  getReport,
  getResolutionCandidates,
  getTimeline,
  ingestFile,
  listClaims,
  listDocuments,
  listEntities,
  listEvidence,
  mergeEntities,
  searchInvestigation,
  type Claim,
  type ContradictionItem,
  type DocumentItem,
  type Entity,
  type EvidenceItem,
  type FinancialReconciliation,
  type GraphData,
  type Investigation,
  type InvestigationReport,
  type ResolutionCandidate,
  type SearchResultItem,
  type TimelineEvent,
} from "@/lib/api";

const ENTITY_SCHEMAS = ["Person", "Organization", "Company", "Property", "Asset"];

type ActiveTab = "overview" | "graph" | "timeline" | "contradictions" | "financials" | "resolution" | "report";

export default function InvestigationPage() {
  const params = useParams<{ id: string }>();
  const [activeTab, setActiveTab] = useState<ActiveTab>("overview");
  const [item, setItem] = useState<Investigation | null>(null);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchType, setSearchType] = useState("all");
  const [searchResults, setSearchResults] = useState<SearchResultItem[] | null>(null);
  const [searching, setSearching] = useState(false);

  // Form states
  const [name, setName] = useState("");
  const [schema, setSchema] = useState("Person");
  const [extracting, setExtracting] = useState(false);

  // Forensic Tab States
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [graphEvidenceOnly, setGraphEvidenceOnly] = useState(false);
  const [graphMaxHops, setGraphMaxHops] = useState<number>(2);
  const [graphLoading, setGraphLoading] = useState(false);

  const [timelineEvents, setTimelineEvents] = useState<TimelineEvent[]>([]);
  const [timelineLoading, setTimelineLoading] = useState(false);

  const [contradictions, setContradictions] = useState<ContradictionItem[]>([]);
  const [contradictionsLoading, setContradictionsLoading] = useState(false);

  const [selectedEntityForFin, setSelectedEntityForFin] = useState<string>("");
  const [financialRecon, setFinancialRecon] = useState<FinancialReconciliation | null>(null);
  const [financialLoading, setFinancialLoading] = useState(false);

  const [resolutionCandidates, setResolutionCandidates] = useState<ResolutionCandidate[]>([]);
  const [resolvingLoading, setResolvingLoading] = useState(false);

  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [reportLoading, setReportLoading] = useState(false);

  const loadBase = useCallback(async () => {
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
      if (entityRows.length > 0 && !selectedEntityForFin) {
        setSelectedEntityForFin(entityRows[0].id);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not load investigation workspace. Check connection and try again.");
    }
  }, [params.id, selectedEntityForFin]);

  useEffect(() => {
    loadBase();
  }, [loadBase]);

  // Tab-specific fetchers
  const loadGraph = useCallback(async () => {
    if (!params.id) return;
    setGraphLoading(true);
    try {
      const data = await getGraph(params.id, {
        evidence_only: graphEvidenceOnly,
        max_hops: graphMaxHops,
      });
      setGraphData(data);
    } catch {
      setError("Could not load knowledge graph. Verify that claims and entities are extracted.");
    } finally {
      setGraphLoading(false);
    }
  }, [params.id, graphEvidenceOnly, graphMaxHops]);

  const loadTimeline = useCallback(async () => {
    if (!params.id) return;
    setTimelineLoading(true);
    try {
      const data = await getTimeline(params.id);
      setTimelineEvents(data);
    } catch {
      setError("Could not load timeline. Verify that timestamped events exist.");
    } finally {
      setTimelineLoading(false);
    }
  }, [params.id]);

  const loadContradictions = useCallback(async () => {
    if (!params.id) return;
    setContradictionsLoading(true);
    try {
      const data = await getContradictions(params.id);
      setContradictions(data);
    } catch {
      setError("Could not load contradictions. Refresh or re-extract claims.");
    } finally {
      setContradictionsLoading(false);
    }
  }, [params.id]);

  const loadFinancials = useCallback(async (entityId: string) => {
    if (!params.id || !entityId) return;
    setFinancialLoading(true);
    try {
      const data = await getFinancialReconciliation(params.id, entityId);
      setFinancialRecon(data);
    } catch {
      setError("Could not compute financial reconciliation. Select a target entity and try again.");
    } finally {
      setFinancialLoading(false);
    }
  }, [params.id]);

  const loadResolution = useCallback(async () => {
    if (!params.id) return;
    setResolvingLoading(true);
    try {
      const candidates = await getResolutionCandidates(params.id);
      setResolutionCandidates(candidates);
    } catch {
      setError("Could not load resolution candidates. Refresh and try again.");
    } finally {
      setResolvingLoading(false);
    }
  }, [params.id]);

  const loadReport = useCallback(async () => {
    if (!params.id) return;
    setReportLoading(true);
    try {
      const data = await getReport(params.id, false);
      setReport(data);
    } catch {
      setError("Could not generate forensic report. Check evidence attachments.");
    } finally {
      setReportLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    if (activeTab === "graph") loadGraph();
    else if (activeTab === "timeline") loadTimeline();
    else if (activeTab === "contradictions") loadContradictions();
    else if (activeTab === "financials" && selectedEntityForFin) loadFinancials(selectedEntityForFin);
    else if (activeTab === "resolution") loadResolution();
    else if (activeTab === "report") loadReport();
  }, [activeTab, loadGraph, loadTimeline, loadContradictions, loadFinancials, loadResolution, loadReport, selectedEntityForFin]);

  async function onSearch(event: FormEvent) {
    event.preventDefault();
    if (!params.id || !searchQuery.trim()) return;
    setSearching(true);
    try {
      const res = await searchInvestigation(params.id, searchQuery.trim(), searchType);
      setSearchResults(res.results);
    } catch {
      setError("Search failed. Check query and try again.");
    } finally {
      setSearching(false);
    }
  }

  async function onAddEntity(event: FormEvent) {
    event.preventDefault();
    if (!params.id || !name.trim()) return;
    try {
      await createEntity(params.id, { canonical_name: name.trim(), schema });
      setName("");
      await loadBase();
      setSuccessMsg("Entity added.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not add entity. Check name and try again.");
    }
  }

  async function onExtract() {
    if (!params.id) return;
    setExtracting(true);
    try {
      await extractInvestigation(params.id);
      await loadBase();
      setSuccessMsg("Extraction completed.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Extraction failed. Verify documents contain readable text.");
    } finally {
      setExtracting(false);
    }
  }

  async function onUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!params.id) return;
    const form = event.currentTarget;
    const input = form.elements.namedItem("file") as HTMLInputElement;
    const file = input?.files?.[0];
    if (!file) return;
    try {
      await ingestFile(params.id, file);
      form.reset();
      await loadBase();
      setSuccessMsg("Document ingested.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Upload failed. Verify file format and size, then try again.");
    }
  }

  async function onMerge(sourceId: string, targetId: string) {
    if (!params.id) return;
    try {
      await mergeEntities(params.id, sourceId, targetId);
      await loadBase();
      await loadResolution();
      setSuccessMsg("Entities merged.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not merge entities. Check target entity and try again.");
    }
  }

  if (!item && !error) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6 text-sm text-[#8a8674]">
        Loading investigation workspace…
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {/* Header */}
      <header className="border-b border-[#262922] pb-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <Link href="/" className="text-xs text-[#8a8674] hover:text-[#ece7d5]">
                ← Investigations
              </Link>
              <span className="text-xs text-[#4a4c40]">/</span>
              <span className="font-mono text-xs uppercase tracking-wider text-[#b4532a]">
                {item?.status}
              </span>
            </div>
            <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#ece7d5]">
              {item?.name}
            </h1>
            <p className="mt-1 text-sm text-[#8a8674] max-w-2xl">{item?.description}</p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={onExtract}
              disabled={extracting}
              className="rounded bg-[#b4532a] px-4 py-2 text-xs font-medium text-[#ece7d5] hover:bg-[#c85f32] disabled:opacity-50 transition"
            >
              {extracting ? "Extracting…" : "Extract Assertions"}
            </button>
          </div>
        </div>

        {/* Target Entities Badges */}
        {item?.target_entities && item.target_entities.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs text-[#8a8674]">Target Subjects:</span>
            {item.target_entities.map((target, idx) => (
              <span
                key={idx}
                className="rounded border border-[#3a3d32] bg-[#1a1c17] px-2 py-0.5 font-mono text-xs text-[#ece7d5]"
              >
                {target}
              </span>
            ))}
          </div>
        )}

        {/* Global Notifications */}
        {error && (
          <div className="mt-4 rounded border border-[#cf4d44] bg-[#221312] p-3 text-xs text-[#cf4d44] flex justify-between">
            <span>{error}</span>
            <button onClick={() => setError(null)} className="underline">Dismiss</button>
          </div>
        )}
        {successMsg && (
          <div className="mt-4 rounded border border-[#7d8a4e] bg-[#151c12] p-3 text-xs text-[#7d8a4e]">
            {successMsg}
          </div>
        )}

        {/* Navigation Tabs */}
        <nav className="mt-6 flex flex-wrap gap-2 border-b border-[#262922] pb-px">
          {(
            [
              ["overview", "Evidence & Ingestion"],
              ["graph", "Graph"],
              ["timeline", "Timeline"],
              ["contradictions", "Contradictions"],
              ["financials", "Wealth Ledger"],
              ["resolution", "Entity Resolution"],
              ["report", "Dossier Report"],
            ] as [ActiveTab, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              className={`px-3 py-2 text-xs font-medium border-b-2 transition ${
                activeTab === key
                  ? "border-[#b4532a] text-[#ece7d5]"
                  : "border-transparent text-[#8a8674] hover:text-[#ece7d5]"
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>

      {/* Tab Panels */}
      <main className="mt-6">
        {/* TAB 1: OVERVIEW & INGESTION */}
        {activeTab === "overview" && (
          <div className="grid gap-8 lg:grid-cols-2">
            {/* Left Column: Entities & Claims */}
            <div className="space-y-6">
              {/* Add Entity Card */}
              <div className="rounded border border-[#262922] bg-[#151713] p-4">
                <h2 className="text-sm font-medium text-[#ece7d5]">Register Target Entity</h2>
                <form onSubmit={onAddEntity} className="mt-3 flex gap-2">
                  <select
                    value={schema}
                    onChange={(e) => setSchema(e.target.value)}
                    className="rounded border border-[#3a3d32] bg-[#0c0d0b] px-3 py-1.5 text-xs text-[#ece7d5]"
                  >
                    {ENTITY_SCHEMAS.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Canonical Name (e.g. Arun Kumar)"
                    className="flex-1 rounded border border-[#3a3d32] bg-[#0c0d0b] px-3 py-1.5 text-xs text-[#ece7d5] placeholder-[#6a6858]"
                  />
                  <button
                    type="submit"
                    className="rounded bg-[#2a2d24] px-4 py-1.5 text-xs font-medium text-[#ece7d5] hover:bg-[#3a3d32]"
                  >
                    Add Entity
                  </button>
                </form>
              </div>

              {/* Entities List */}
              <div className="rounded border border-[#262922] bg-[#151713] p-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-medium text-[#ece7d5]">
                    Tracked Entities ({entities.length})
                  </h2>
                </div>
                <div className="mt-3 divide-y divide-[#262922] max-h-72 overflow-y-auto">
                  {entities.length === 0 ? (
                    <div className="py-4 text-xs text-[#8a8674]">
                      No entities registered. Add a target entity above or extract from evidence.
                    </div>
                  ) : (
                    entities.map((e) => (
                      <div key={e.id} className="py-2 flex items-center justify-between text-xs">
                        <div>
                          <span className="font-medium text-[#ece7d5]">{e.canonical_name}</span>
                          {e.aliases && e.aliases.length > 0 && (
                            <span className="ml-2 text-[#8a8674]">
                              aka {e.aliases.join(", ")}
                            </span>
                          )}
                        </div>
                        <span className="rounded bg-[#22241d] px-2 py-0.5 font-mono text-[10px] text-[#a8a28e]">
                          {e.schema}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Grounded Claims List */}
              <div className="rounded border border-[#262922] bg-[#151713] p-4">
                <h2 className="text-sm font-medium text-[#ece7d5]">
                  Extracted Claims ({claims.length})
                </h2>
                <div className="mt-3 divide-y divide-[#262922] max-h-72 overflow-y-auto">
                  {claims.length === 0 ? (
                    <div className="py-4 text-xs text-[#8a8674]">
                      No claims extracted yet. Ingest documents and click Extract Assertions.
                    </div>
                  ) : (
                    claims.map((c) => (
                      <div key={c.id} className="py-2.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-[#b4532a]">{c.predicate}</span>
                          <span className="font-mono text-[10px] text-[#8a8674]">{c.claim_status}</span>
                        </div>
                        {c.value && (
                          <div className="mt-1 font-mono text-[#ece7d5]">Value: {c.value}</div>
                        )}
                        {c.evidence_id && (
                          <div className="mt-1 border-l-2 border-[#b4532a] pl-2 italic text-[#a8a28e]">
                            Grounded in Evidence: <span className="font-mono text-[10px]">{c.evidence_id}</span>
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>

            {/* Right Column: Ingestion & Search */}
            <div className="space-y-6">
              {/* Document Ingest Card */}
              <div className="rounded border border-[#262922] bg-[#151713] p-4">
                <h2 className="text-sm font-medium text-[#ece7d5]">Upload Documents</h2>
                <form onSubmit={onUpload} className="mt-3 flex gap-2">
                  <input
                    type="file"
                    name="file"
                    accept=".pdf,.txt,.json"
                    className="flex-1 text-xs text-[#8a8674] file:mr-3 file:rounded file:border-0 file:bg-[#2a2d24] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-[#ece7d5] hover:file:bg-[#3a3d32]"
                  />
                  <button
                    type="submit"
                    className="rounded bg-[#b4532a] px-4 py-1.5 text-xs font-medium text-[#ece7d5] hover:bg-[#c85f32]"
                  >
                    Ingest Document
                  </button>
                </form>

                {/* Ingested Documents List */}
                <div className="mt-4 divide-y divide-[#262922]">
                  {documents.length === 0 ? (
                    <div className="py-2 text-xs text-[#8a8674]">
                      No documents stored yet. Upload a PDF, text, or JSON file above.
                    </div>
                  ) : (
                    documents.map((d) => (
                      <div key={d.id} className="py-2 flex items-center justify-between text-xs">
                        <div className="truncate max-w-[280px]">
                          <div className="font-medium text-[#ece7d5] truncate">{d.title}</div>
                          <div className="font-mono text-[10px] text-[#8a8674] truncate">
                            SHA: {d.content_hash}
                          </div>
                        </div>
                        <span className="rounded bg-[#1e2417] px-2 py-0.5 font-mono text-[10px] text-[#7d8a4e]">
                          {d.extraction_status}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Hybrid Workspace Search */}
              <div className="rounded border border-[#262922] bg-[#151713] p-4">
                <h2 className="text-sm font-medium text-[#ece7d5]">Evidentiary Hybrid Search</h2>
                <form onSubmit={onSearch} className="mt-3 flex gap-2">
                  <select
                    value={searchType}
                    onChange={(e) => setSearchType(e.target.value)}
                    className="rounded border border-[#3a3d32] bg-[#0c0d0b] px-3 py-1.5 text-xs text-[#ece7d5]"
                  >
                    <option value="all">All Types</option>
                    <option value="entity">Entities</option>
                    <option value="claim">Claims</option>
                    <option value="document_chunk">Chunks</option>
                  </select>
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search entities, amounts, evidence spans..."
                    className="flex-1 rounded border border-[#3a3d32] bg-[#0c0d0b] px-3 py-1.5 text-xs text-[#ece7d5] placeholder-[#6a6858]"
                  />
                  <button
                    type="submit"
                    disabled={searching}
                    className="rounded bg-[#b4532a] px-4 py-1.5 text-xs font-medium text-[#ece7d5] hover:bg-[#c85f32] disabled:opacity-50"
                  >
                    {searching ? "Searching…" : "Search"}
                  </button>
                </form>

                {searchResults && (
                  <div className="mt-4 space-y-3 max-h-96 overflow-y-auto">
                    <div className="text-xs text-[#8a8674]">
                      {searchResults.length} results found for &quot;{searchQuery}&quot;
                    </div>
                    {searchResults.map((r) => (
                      <div key={r.id} className="rounded border border-[#2a2c24] bg-[#0c0d0b] p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-[#ece7d5]">{r.title}</span>
                          <span className="font-mono text-[10px] text-[#b4532a] uppercase">{r.type}</span>
                        </div>
                        <p className="mt-1 text-[#a8a28e]">{r.snippet}</p>
                        {r.evidence?.quoted_span && (
                          <div className="mt-2 border-l-2 border-[#b4532a] pl-2 italic text-[#ece7d5]">
                            &quot;{r.evidence.quoted_span}&quot;
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: KNOWLEDGE GRAPH */}
        {activeTab === "graph" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#262922] pb-4">
              <div>
                <h2 className="text-base font-medium text-[#ece7d5]">Relational Knowledge Graph</h2>
                <p className="text-xs text-[#8a8674]">1 to 3-hop recursive entity and ownership traversal</p>
              </div>
              <div className="flex items-center gap-4 text-xs">
                <label className="flex items-center gap-2 text-[#ece7d5]">
                  <input
                    type="checkbox"
                    checked={graphEvidenceOnly}
                    onChange={(e) => setGraphEvidenceOnly(e.target.checked)}
                    className="rounded border-[#3a3d32] bg-[#0c0d0b]"
                  />
                  Evidence-Backed Only
                </label>
                <select
                  value={graphMaxHops}
                  onChange={(e) => setGraphMaxHops(Number(e.target.value))}
                  className="rounded border border-[#3a3d32] bg-[#0c0d0b] px-2 py-1 text-xs text-[#ece7d5]"
                >
                  <option value={1}>1 Hop</option>
                  <option value={2}>2 Hops</option>
                  <option value={3}>3 Hops</option>
                </select>
                <button
                  onClick={loadGraph}
                  className="rounded bg-[#2a2d24] px-3 py-1 font-medium text-[#ece7d5] hover:bg-[#3a3d32]"
                >
                  Refresh Graph
                </button>
              </div>
            </div>

            {graphLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Loading graph topology…</div>
            ) : !graphData || graphData.edges.length === 0 ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">
                No relational connections mapped yet. Run extraction to discover relationships.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-3 text-center">
                    <div className="text-lg font-semibold text-[#ece7d5]">{graphData.nodes.length}</div>
                    <div className="text-[10px] text-[#8a8674] uppercase tracking-wider">Nodes</div>
                  </div>
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-3 text-center">
                    <div className="text-lg font-semibold text-[#b4532a]">{graphData.edges.length}</div>
                    <div className="text-[10px] text-[#8a8674] uppercase tracking-wider">Edges</div>
                  </div>
                </div>

                {/* Edge Inspector Table */}
                <div className="overflow-x-auto rounded border border-[#262922]">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[#1c1f19] text-[#8a8674] font-mono text-[10px] uppercase">
                      <tr>
                        <th className="p-3">Subject</th>
                        <th className="p-3">Predicate</th>
                        <th className="p-3">Object</th>
                        <th className="p-3">Confidence</th>
                        <th className="p-3">Evidence Linked</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#262922] bg-[#0c0d0b] text-[#ece7d5]">
                      {graphData.edges.map((e) => {
                        const sub = graphData.nodes.find((n) => n.id === e.subject_id);
                        const obj = graphData.nodes.find((n) => n.id === e.object_id);
                        return (
                          <tr key={e.id} className="hover:bg-[#151713]">
                            <td className="p-3 font-medium">{sub?.canonical_name || e.subject_id}</td>
                            <td className="p-3 font-mono text-[#b4532a]">{e.predicate}</td>
                            <td className="p-3 font-medium">{obj?.canonical_name || e.object_id}</td>
                            <td className="p-3 font-mono">
                              {e.confidence ? `${Math.round(e.confidence * 100)}%` : "100%"}
                            </td>
                            <td className="p-3 font-mono text-[#7d8a4e]">
                              {e.evidence_ids.length > 0 ? `${e.evidence_ids.length} citations` : "0 (Ungrounded)"}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: TIMELINE */}
        {activeTab === "timeline" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="border-b border-[#262922] pb-4">
              <h2 className="text-base font-medium text-[#ece7d5]">Chronological Timeline</h2>
              <p className="text-xs text-[#8a8674]">Chronological events reconstructed from filings, transactions, and registry dates</p>
            </div>

            {timelineLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Loading chronological timeline…</div>
            ) : timelineEvents.length === 0 ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">
                No timeline events recorded yet. Run extraction on dated evidence to build the timeline.
              </div>
            ) : (
              <div className="relative border-l border-[#262922] ml-4 space-y-6 pl-6">
                {timelineEvents.map((ev) => (
                  <div key={ev.id} className="relative">
                    <div className="absolute -left-[31px] top-1 h-2.5 w-2.5 rounded-full bg-[#b4532a]" />
                    <div className="font-mono text-xs text-[#b4532a]">{ev.timestamp ? ev.timestamp.slice(0, 10) : "Undated"}</div>
                    <div className="mt-0.5 text-sm font-medium text-[#ece7d5]">{ev.event_type}</div>
                    <p className="mt-1 text-xs text-[#a8a28e]">{ev.description}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: CONTRADICTIONS */}
        {activeTab === "contradictions" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="border-b border-[#262922] pb-4">
              <h2 className="text-base font-medium text-[#ece7d5]">Cross-Source Contradictions</h2>
              <p className="text-xs text-[#8a8674]">Automated discrepancy detection distinguishing semantic differences from direct factual conflicts</p>
            </div>

            {contradictionsLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Scanning for conflicting assertions…</div>
            ) : contradictions.length === 0 ? (
              <div className="py-12 text-center text-xs text-[#7d8a4e]">
                No contradictory assertions found across ingested documents.
              </div>
            ) : (
              <div className="space-y-4">
                {contradictions.map((con, idx) => (
                  <div key={idx} className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-xs space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                            con.type === "DIRECT_CONTRADICTION"
                              ? "bg-[#221312] text-[#cf4d44] border border-[#cf4d44]"
                              : "bg-[#242115] text-[#d97706] border border-[#d97706]"
                          }`}
                        >
                          {con.type}
                        </span>
                        <span className="font-medium text-[#ece7d5]">{con.subject_name}</span>
                      </div>
                      <span className="font-mono text-[#8a8674]">{con.predicate}</span>
                    </div>

                    <p className="text-[#ece7d5]">{con.explanation}</p>

                    <div className="grid gap-3 sm:grid-cols-2 pt-2 border-t border-[#262922]">
                      <div className="rounded border border-[#262922] bg-[#151713] p-3">
                        <div className="text-[10px] font-mono text-[#8a8674]">Assertion A</div>
                        <div className="font-mono text-sm font-semibold text-[#ece7d5] mt-1">
                          {con.claim_a.value || "No value"} {con.claim_a.unit || ""}
                        </div>
                        {con.claim_a.evidence_quote && (
                          <div className="mt-2 text-xs italic text-[#a8a28e]">
                            &quot;{con.claim_a.evidence_quote}&quot;
                          </div>
                        )}
                      </div>
                      <div className="rounded border border-[#262922] bg-[#151713] p-3">
                        <div className="text-[10px] font-mono text-[#8a8674]">Assertion B</div>
                        <div className="font-mono text-sm font-semibold text-[#ece7d5] mt-1">
                          {con.claim_b.value || "No value"} {con.claim_b.unit || ""}
                        </div>
                        {con.claim_b.evidence_quote && (
                          <div className="mt-2 text-xs italic text-[#a8a28e]">
                            &quot;{con.claim_b.evidence_quote}&quot;
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 5: FINANCIAL AUDIT */}
        {activeTab === "financials" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#262922] pb-4">
              <div>
                <h2 className="text-base font-medium text-[#ece7d5]">Forensic Wealth Reconciliation</h2>
                <p className="text-xs text-[#8a8674]">Scenario reconstruction identifying UNRECONCILED_RESIDUAL wealth</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-[#8a8674]">Audit Target:</span>
                <select
                  value={selectedEntityForFin}
                  onChange={(e) => setSelectedEntityForFin(e.target.value)}
                  className="rounded border border-[#3a3d32] bg-[#0c0d0b] px-3 py-1.5 text-xs text-[#ece7d5]"
                >
                  {entities.map((e) => (
                    <option key={e.id} value={e.id}>{e.canonical_name} ({e.schema})</option>
                  ))}
                </select>
              </div>
            </div>

            {financialLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Computing forensic wealth ledger…</div>
            ) : !financialRecon ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">
                Select an audit target above to reconcile declared assets with documented transactions.
              </div>
            ) : (
              <div className="space-y-6">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-center">
                    <div className="text-xl font-mono font-bold text-[#ece7d5]">
                      ₹{(financialRecon.total_assets / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-[#8a8674] uppercase mt-1">Total Documented Assets</div>
                  </div>
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-center">
                    <div className="text-xl font-mono font-bold text-[#ece7d5]">
                      ₹{(financialRecon.total_liabilities / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-[#8a8674] uppercase mt-1">Documented Liabilities</div>
                  </div>
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-center">
                    <div className="text-xl font-mono font-bold text-[#moss]">
                      ₹{(financialRecon.net_worth / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-[#8a8674] uppercase mt-1">Net Worth</div>
                  </div>
                  <div className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-center">
                    <div
                      className={`text-xl font-mono font-bold ${
                        financialRecon.unreconciled_residual > 0 ? "text-[#cf4d44]" : "text-[#7d8a4e]"
                      }`}
                    >
                      ₹{(financialRecon.unreconciled_residual / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-[#8a8674] uppercase mt-1">Unreconciled Residual</div>
                  </div>
                </div>

                <div className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-xs space-y-2">
                  <div className="font-semibold text-[#ece7d5]">Forensic Status: <span className="font-mono text-[#b4532a]">{financialRecon.status}</span></div>
                  <p className="text-[#a8a28e]">
                    Expected wealth computed from documented salary income (₹{(financialRecon.documented_income / 10000000).toFixed(2)} Cr) and documented borrowings (₹{(financialRecon.documented_borrowing / 10000000).toFixed(2)} Cr).
                  </p>
                  <div className="text-[11px] text-[#8a8674] pt-2">
                    Evidence Footprint: {financialRecon.evidence_references.length} verified citation rows.
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: ENTITY RESOLUTION */}
        {activeTab === "resolution" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="border-b border-[#262922] pb-4">
              <h2 className="text-base font-medium text-[#ece7d5]">Duplicate & Alias Resolution</h2>
              <p className="text-xs text-[#8a8674]">Deterministic identifier matching and normalized fuzzy name similarity</p>
            </div>

            {resolvingLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Scanning entity resolution candidates…</div>
            ) : resolutionCandidates.length === 0 ? (
              <div className="py-12 text-center text-xs text-[#7d8a4e]">
                No pending duplicate candidate pairs detected.
              </div>
            ) : (
              <div className="space-y-4">
                {resolutionCandidates.map((cand, idx) => (
                  <div key={idx} className="rounded border border-[#262922] bg-[#0c0d0b] p-4 text-xs flex flex-wrap items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-3">
                        <span className="font-medium text-[#ece7d5]">{cand.entity_a_name}</span>
                        <span className="font-mono text-[#8a8674]">↔</span>
                        <span className="font-medium text-[#ece7d5]">{cand.entity_b_name}</span>
                      </div>
                      <div className="text-[#a8a28e] flex items-center gap-2">
                        <span className="font-mono text-[#b4532a]">{cand.method}</span>
                        <span>•</span>
                        <span>{cand.reason}</span>
                        <span>•</span>
                        <span className="font-mono text-[#7d8a4e]">Score: {Math.round(cand.score * 100)}%</span>
                      </div>
                    </div>
                    <button
                      onClick={() => onMerge(cand.entity_b_id, cand.entity_a_id)}
                      className="rounded bg-[#b4532a] px-3 py-1.5 font-medium text-[#ece7d5] hover:bg-[#c85f32]"
                    >
                      Merge into {cand.entity_a_name}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 7: EVIDENCE REPORT */}
        {activeTab === "report" && (
          <div className="rounded border border-[#262922] bg-[#151713] p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#262922] pb-4">
              <div>
                <h2 className="text-base font-medium text-[#ece7d5]">Evidence-Backed Investigation Report</h2>
                <p className="text-xs text-[#8a8674]">100% citation grounding report generator with legal audit validation</p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={loadReport}
                  className="rounded bg-[#2a2d24] px-4 py-2 text-xs font-medium text-[#ece7d5] hover:bg-[#3a3d32]"
                >
                  Generate Report
                </button>
              </div>
            </div>

            {reportLoading ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">Compiling report and verifying citations…</div>
            ) : !report ? (
              <div className="py-12 text-center text-xs text-[#8a8674]">
                Click Generate Report to compile and verify all evidence citations.
              </div>
            ) : (
              <div className="space-y-6">
                <div className="flex items-center gap-6 rounded border border-[#262922] bg-[#0c0d0b] p-4 text-xs">
                  <div>
                    <div className="text-[10px] text-[#8a8674] uppercase">Citation Coverage</div>
                    <div className="text-xl font-mono font-bold text-[#7d8a4e]">
                      {report.citation_coverage_pct}%
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-[#8a8674] uppercase">Legal Audit Validation</div>
                    <div className={`font-mono font-bold ${report.validation.is_valid ? "text-[#7d8a4e]" : "text-[#cf4d44]"}`}>
                      {report.validation.is_valid ? "Verified (100% Grounded)" : "Review required (unsupported claims)"}
                    </div>
                  </div>
                </div>

                <div className="rounded border border-[#262922] bg-[#0c0d0b] p-6 text-xs text-[#ece7d5] font-mono whitespace-pre-wrap max-h-[500px] overflow-y-auto leading-relaxed">
                  {report.markdown}
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
