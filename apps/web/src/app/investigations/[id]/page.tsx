"use client";

import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  createEntity,
  extractInvestigation,
  getContradictions,
  getFinancialReconciliation,
  applyIdentifierMerges,
  getGraph,
  getInvestigation,
  getMergeDecisions,
  getReport,
  getResolutionCandidates,
  getTimeline,
  ingestFile,
  listClaims,
  listDocuments,
  listEntities,
  listEvidence,
  mergeEntities,
  unmergeEntities,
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
  type MergeDecision,
  type ResolutionCandidate,
  type SearchResultItem,
  type TimelineEvent,
} from "@/lib/api";

const ENTITY_SCHEMAS = ["Person", "Organization", "Company", "Property", "Asset"];

type ActiveTab = "overview" | "graph" | "timeline" | "contradictions" | "financials" | "resolution" | "report";
type CheckStatus = "idle" | "loading" | "ready" | "error";

type PendingMerge = {
  sourceId: string;
  targetId: string;
  sourceName: string;
  targetName: string;
  method?: string;
  reason?: string;
  score?: number;
};

function formatConfidence(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "Not scored";
  return `${Math.round(value * 100)}%`;
}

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
  const [contradictionsStatus, setContradictionsStatus] = useState<CheckStatus>("idle");

  const [selectedEntityForFin, setSelectedEntityForFin] = useState<string>("");
  const [financialRecon, setFinancialRecon] = useState<FinancialReconciliation | null>(null);
  const [financialLoading, setFinancialLoading] = useState(false);

  const [resolutionCandidates, setResolutionCandidates] = useState<ResolutionCandidate[]>([]);
  const [mergeDecisions, setMergeDecisions] = useState<MergeDecision[]>([]);
  const [resolutionStatus, setResolutionStatus] = useState<CheckStatus>("idle");
  const [pendingMerge, setPendingMerge] = useState<PendingMerge | null>(null);
  const [merging, setMerging] = useState(false);
  const [extractionRan, setExtractionRan] = useState(false);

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
    setContradictionsStatus("loading");
    try {
      const data = await getContradictions(params.id);
      setContradictions(data);
      setContradictionsStatus("ready");
    } catch {
      setContradictionsStatus("error");
      setError("Could not load contradictions. Refresh or re-extract claims.");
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
    setResolutionStatus("loading");
    try {
      const [candidates, decisions] = await Promise.all([
        getResolutionCandidates(params.id),
        getMergeDecisions(params.id),
      ]);
      setResolutionCandidates(candidates);
      setMergeDecisions(decisions);
      setResolutionStatus("ready");
    } catch {
      setResolutionStatus("error");
      setError("Could not load resolution candidates. Refresh and try again.");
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
      setExtractionRan(true);
      setContradictionsStatus("idle");
      setResolutionStatus("idle");
      await loadBase();
      if (activeTab === "contradictions") await loadContradictions();
      if (activeTab === "resolution") await loadResolution();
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
    if (!params.id || merging) return;
    setMerging(true);
    try {
      const pending = pendingMerge;
      await mergeEntities(params.id, sourceId, targetId, {
        method: pending?.method,
        reason: pending?.reason,
        score: pending?.score,
      });
      setPendingMerge(null);
      await loadBase();
      await loadResolution();
      setSuccessMsg("Entities merged into one node. The reason is recorded and can be undone.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not merge entities. Check target entity and try again.");
    } finally {
      setMerging(false);
    }
  }

  async function onUnmerge(matchId: string) {
    if (!params.id || merging) return;
    setMerging(true);
    try {
      await unmergeEntities(params.id, matchId);
      await loadBase();
      await loadResolution();
      setSuccessMsg("Merge undone. The source entity is a separate node again.");
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not undo the merge.");
    } finally {
      setMerging(false);
    }
  }

  async function onApplyIdentifiers() {
    if (!params.id || merging) return;
    setMerging(true);
    try {
      const applied = await applyIdentifierMerges(params.id);
      await loadBase();
      await loadResolution();
      setSuccessMsg(
        applied.length === 0
          ? "No shared identifiers to merge. Similar names were left as candidates."
          : `Merged ${applied.length} shared-identifier pair${applied.length === 1 ? "" : "s"}. Similar names were not merged.`,
      );
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Could not merge shared identifiers.");
    } finally {
      setMerging(false);
    }
  }

  const evidenceById = new Map(evidence.map((row) => [row.id, row]));
  const assertionsPresent = extractionRan || claims.length > 0 || evidence.length > 0;

  if (!item && !error) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6 text-sm text-muted">
        Loading investigation workspace…
      </div>
    );
  }

  // Map event types to signature Cursor timeline pastel pills
  const getTimelinePillClass = (eventType: string) => {
    const t = eventType.toUpperCase();
    if (t.includes("INCORPORATION") || t.includes("CREATION")) {
      return "bg-[#dfa88f] text-ink"; // peach (thinking)
    }
    if (t.includes("TRANSACTION") || t.includes("PURCHASE") || t.includes("SALE")) {
      return "bg-[#9fc9a2] text-ink"; // mint (grep)
    }
    if (t.includes("FILING") || t.includes("DECLARATION") || t.includes("REPORT")) {
      return "bg-[#9fbbe0] text-ink"; // pastel blue (read)
    }
    if (t.includes("DIRECTOR") || t.includes("APPOINTMENT") || t.includes("SHARE")) {
      return "bg-[#c0a8dd] text-ink"; // lavender (edit)
    }
    return "bg-[#c08532] text-white"; // warm gold (done)
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {/* Header */}
      <header className="mb-8 border-b border-hairline pb-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2.5">
              <Link href="/" className="text-xs text-muted hover:text-ink transition-colors">
                ← Investigations
              </Link>
              <span className="text-xs text-hairline-strong">/</span>
              <span className="rounded-pill border border-hairline bg-surface-strong px-2.5 py-0.5 font-mono text-[11px] uppercase tracking-wider text-ink">
                {item?.status}
              </span>
            </div>
            <h1 className="mt-2.5 text-2xl font-normal tracking-[-0.03em] text-ink">
              {item?.name}
            </h1>
            <p className="mt-1 max-w-2xl text-sm leading-relaxed text-body">{item?.description}</p>
          </div>

          <div className="flex items-center gap-3">
            {documents.length === 0 ? (
              <p className="max-w-xs text-xs text-muted">
                Ingest a document before extracting assertions.
              </p>
            ) : (
              <button
                type="button"
                onClick={onExtract}
                disabled={extracting}
                className="rounded-md bg-primary hover:bg-primary-active px-4 py-2 text-xs font-medium uppercase tracking-[0.04em] text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
              >
                {extracting ? "Extracting…" : "Extract Assertions"}
              </button>
            )}
          </div>
        </div>

        {/* Target Entities Badges */}
        {item?.target_entities && item.target_entities.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs text-muted">Target Subjects:</span>
            {item.target_entities.map((target, idx) => (
              <span
                key={idx}
                className="rounded-pill border border-hairline bg-surface-strong px-2.5 py-0.5 font-mono text-xs text-ink"
              >
                {target}
              </span>
            ))}
          </div>
        )}

        {/* Global Notifications */}
        {error && (
          <div className="mt-4 flex items-center justify-between rounded-md border border-semantic-error/30 bg-semantic-error/10 p-3.5 text-xs text-semantic-error">
            <span>{error}</span>
            <button onClick={() => setError(null)} className="font-medium underline hover:opacity-80">
              Dismiss
            </button>
          </div>
        )}
        {successMsg && (
          <div className="mt-4 rounded-md border border-semantic-success/30 bg-semantic-success/10 p-3.5 text-xs text-semantic-success">
            {successMsg}
          </div>
        )}

        {/* Navigation Tabs */}
        <nav className="mt-6 flex flex-wrap gap-1 border-b border-hairline pb-px">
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
              className={`px-3.5 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                activeTab === key
                  ? "border-primary text-ink"
                  : "border-transparent text-muted hover:text-ink hover:border-hairline-strong"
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
              <div className="rounded-lg border border-hairline bg-surface-card p-5">
                <h2 className="text-sm font-semibold tracking-[-0.01em] text-ink">Register Target Entity</h2>
                <form onSubmit={onAddEntity} className="mt-3.5 flex gap-2">
                  <select
                    value={schema}
                    onChange={(e) => setSchema(e.target.value)}
                    className="rounded-md border border-hairline bg-canvas-soft px-3 py-1.5 text-xs text-ink outline-none focus:border-primary focus:bg-surface-card transition-colors"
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
                    className="flex-1 rounded-md border border-hairline bg-canvas-soft px-3 py-1.5 text-xs text-ink placeholder:text-muted outline-none focus:border-primary focus:bg-surface-card transition-colors"
                  />
                  <button
                    type="submit"
                    className="rounded-md border border-hairline-strong bg-surface-card px-4 py-1.5 text-xs font-medium text-ink hover:bg-canvas-soft transition-colors"
                  >
                    Add Entity
                  </button>
                </form>
              </div>

              {/* Entities List */}
              <div className="rounded-lg border border-hairline bg-surface-card p-5">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold tracking-[-0.01em] text-ink">
                    Tracked Entities ({entities.length})
                  </h2>
                </div>
                <div className="mt-3.5 divide-y divide-hairline max-h-72 overflow-y-auto">
                  {entities.length === 0 ? (
                    <div className="py-4 text-xs text-muted">
                      No entities registered. Add a target entity above or extract from evidence.
                    </div>
                  ) : (
                    entities.map((e) => (
                      <div key={e.id} className="py-2.5 flex items-center justify-between text-xs">
                        <div>
                          <span className="font-medium text-ink">{e.canonical_name}</span>
                          {e.aliases && e.aliases.length > 0 && (
                            <span className="ml-2 text-muted">
                              aka {e.aliases.join(", ")}
                            </span>
                          )}
                        </div>
                        <span className="rounded-pill border border-hairline bg-surface-strong px-2 py-0.5 font-mono text-[10px] text-body">
                          {e.schema}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Grounded Claims List */}
              <div className="rounded-lg border border-hairline bg-surface-card p-5">
                <h2 className="text-sm font-semibold tracking-[-0.01em] text-ink">
                  Extracted Claims ({claims.length})
                </h2>
                <div className="mt-3.5 divide-y divide-hairline max-h-72 overflow-y-auto">
                  {claims.length === 0 ? (
                    <div className="py-4 text-xs text-muted">
                      {documents.length === 0
                        ? "No claims yet. Ingest a document before extracting assertions."
                        : "No claims extracted yet. Run Extract Assertions."}
                    </div>
                  ) : (
                    claims.map((c) => {
                      const cited = c.evidence_id ? evidenceById.get(c.evidence_id) : undefined;
                      const quoted = cited?.quoted_span?.trim();
                      return (
                      <div key={c.id} className="py-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-medium text-primary">{c.predicate}</span>
                          <span className="rounded-pill bg-surface-strong px-2 py-0.5 font-mono text-[10px] text-muted">{c.claim_status}</span>
                        </div>
                        {c.value && (
                          <div className="mt-1 font-mono text-ink">Value: {c.value}</div>
                        )}
                        {c.evidence_id && (
                          <div className="mt-1.5 rounded-md border border-hairline bg-canvas-soft p-2 text-body">
                            {quoted ? (
                              <>
                                <p className="italic text-ink break-words">&ldquo;{quoted}&rdquo;</p>
                                {cited?.page != null && (
                                  <p className="mt-1 font-mono text-[10px] text-muted">Page {cited.page}</p>
                                )}
                              </>
                            ) : (
                              <p>Quoted span unavailable for this claim.</p>
                            )}
                          </div>
                        )}
                      </div>
                      );
                    })
                  )}
                </div>
              </div>
            </div>

            {/* Right Column: Ingestion & Search */}
            <div className="space-y-6">
              {/* Document Ingest Card */}
              <div className="rounded-lg border border-hairline bg-surface-card p-5">
                <h2 className="text-sm font-semibold tracking-[-0.01em] text-ink">Upload Documents</h2>
                <form onSubmit={onUpload} className="mt-3.5 flex gap-2">
                  <input
                    type="file"
                    name="file"
                    accept=".pdf,.txt,.json"
                    className="flex-1 text-xs text-body file:mr-3 file:rounded-md file:border-0 file:bg-surface-strong file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-ink hover:file:bg-hairline-strong transition-colors"
                  />
                  <button
                    type="submit"
                    className="rounded-md bg-primary hover:bg-primary-active px-4 py-1.5 text-xs font-medium text-white transition-colors"
                  >
                    Ingest Document
                  </button>
                </form>

                {/* Ingested Documents List */}
                <div className="mt-4 divide-y divide-hairline">
                  {documents.length === 0 ? (
                    <div className="py-3 text-xs text-muted">
                      No documents stored yet. Upload a PDF, text, or JSON file above.
                    </div>
                  ) : (
                    documents.map((d) => (
                      <div key={d.id} className="py-2.5 flex items-center justify-between text-xs">
                        <div className="truncate max-w-[280px]">
                          <div className="font-medium text-ink truncate">{d.title}</div>
                          <div className="font-mono text-[10px] text-muted truncate">
                            SHA: {d.content_hash}
                          </div>
                        </div>
                        <span className="rounded-pill border border-semantic-success/30 bg-semantic-success/10 px-2 py-0.5 font-mono text-[10px] text-semantic-success">
                          {d.extraction_status}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Hybrid Workspace Search */}
              <div className="rounded-lg border border-hairline bg-surface-card p-5">
                <h2 className="text-sm font-semibold tracking-[-0.01em] text-ink">Evidentiary Hybrid Search</h2>
                <form onSubmit={onSearch} className="mt-3.5 flex gap-2">
                  <select
                    value={searchType}
                    onChange={(e) => setSearchType(e.target.value)}
                    className="rounded-md border border-hairline bg-canvas-soft px-3 py-1.5 text-xs text-ink outline-none focus:border-primary focus:bg-surface-card transition-colors"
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
                    className="flex-1 rounded-md border border-hairline bg-canvas-soft px-3 py-1.5 text-xs text-ink placeholder:text-muted outline-none focus:border-primary focus:bg-surface-card transition-colors"
                  />
                  <button
                    type="submit"
                    disabled={searching}
                    className="rounded-md bg-primary hover:bg-primary-active px-4 py-1.5 text-xs font-medium text-white transition-colors disabled:opacity-50"
                  >
                    {searching ? "Searching…" : "Search"}
                  </button>
                </form>

                {searchResults && (
                  <div className="mt-4 space-y-3 max-h-96 overflow-y-auto">
                    <div className="text-xs text-muted">
                      {searchResults.length} results found for &quot;{searchQuery}&quot;
                    </div>
                    {searchResults.map((r) => (
                      <div key={r.id} className="rounded-md border border-hairline bg-canvas-soft p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-ink">{r.title}</span>
                          <span className="rounded-pill bg-surface-card px-2 py-0.5 font-mono text-[10px] text-primary uppercase">{r.type}</span>
                        </div>
                        <p className="mt-1 text-body">{r.snippet}</p>
                        {r.evidence?.quoted_span && (
                          <div className="mt-2 rounded-r-md border-l-2 border-primary/60 bg-surface-card p-2 italic text-ink">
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
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-hairline pb-4">
              <div>
                <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Relational Knowledge Graph</h2>
                <p className="text-xs text-muted">1 to 3-hop recursive entity and ownership traversal</p>
              </div>
              <div className="flex items-center gap-4 text-xs">
                <label className="flex items-center gap-2 text-ink">
                  <input
                    type="checkbox"
                    checked={graphEvidenceOnly}
                    onChange={(e) => setGraphEvidenceOnly(e.target.checked)}
                    className="rounded border-hairline accent-primary"
                  />
                  Evidence-Backed Only
                </label>
                <select
                  value={graphMaxHops}
                  onChange={(e) => setGraphMaxHops(Number(e.target.value))}
                  className="rounded-md border border-hairline bg-canvas-soft px-2.5 py-1 text-xs text-ink outline-none focus:border-primary"
                >
                  <option value={1}>1 Hop</option>
                  <option value={2}>2 Hops</option>
                  <option value={3}>3 Hops</option>
                </select>
                <button
                  onClick={loadGraph}
                  className="rounded-md border border-hairline-strong bg-surface-card px-3 py-1 font-medium text-ink hover:bg-canvas-soft transition-colors"
                >
                  Refresh Graph
                </button>
              </div>
            </div>

            {graphLoading ? (
              <div className="py-12 text-center text-xs text-muted">Loading graph topology…</div>
            ) : !graphData || graphData.edges.length === 0 ? (
              <div className="py-12 text-center text-xs text-muted">
                No relational connections mapped yet. Run extraction to discover relationships.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-2xl font-normal tracking-[-0.03em] text-ink">{graphData.nodes.length}</div>
                    <div className="text-[10px] text-muted uppercase tracking-wider mt-1">Nodes</div>
                  </div>
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-2xl font-normal tracking-[-0.03em] text-primary">{graphData.edges.length}</div>
                    <div className="text-[10px] text-muted uppercase tracking-wider mt-1">Edges</div>
                  </div>
                </div>

                {/* Edge Inspector Table */}
                <div className="overflow-hidden rounded-lg border border-hairline">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-hairline bg-canvas-soft font-mono text-[10px] uppercase text-muted">
                      <tr>
                        <th className="p-3">Subject</th>
                        <th className="p-3">Predicate</th>
                        <th className="p-3">Object</th>
                        <th className="p-3">Confidence</th>
                        <th className="p-3">Evidence Linked</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-hairline bg-surface-card text-ink">
                      {graphData.edges.map((e) => {
                        const sub = graphData.nodes.find((n) => n.id === e.subject_id);
                        const obj = graphData.nodes.find((n) => n.id === e.object_id);
                        return (
                          <tr key={e.id} className="hover:bg-canvas-soft/80 transition-colors">
                            <td className="p-3 font-medium">{sub?.canonical_name || e.subject_id}</td>
                            <td className="p-3 font-mono font-medium text-primary">{e.predicate}</td>
                            <td className="p-3 font-medium">{obj?.canonical_name || e.object_id}</td>
                            <td className="p-3 font-mono">
                              {formatConfidence(e.confidence)}
                            </td>
                            <td className={`p-3 font-mono ${e.evidence_ids.length > 0 ? "text-ink" : "text-body"}`}>
                              {e.evidence_ids.length > 0 ? `${e.evidence_ids.length} citations` : "0 (Ungrounded)"}
                              {e.evidence_ids.map((id) => {
                                const cited = evidenceById.get(id);
                                const quoted = cited?.quoted_span?.trim();
                                if (!quoted) return null;
                                return (
                                  <p key={id} className="mt-1 font-sans text-[11px] italic text-body break-words">
                                    &ldquo;{quoted}&rdquo;
                                    {cited?.page != null ? ` · p. ${cited.page}` : ""}
                                  </p>
                                );
                              })}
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

        {/* TAB 3: TIMELINE (Cursor signature pastel pills) */}
        {activeTab === "timeline" && (
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="border-b border-hairline pb-4">
              <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Chronological Timeline</h2>
              <p className="text-xs text-muted">Chronological events reconstructed from filings, transactions, and registry dates</p>
            </div>

            {timelineLoading ? (
              <div className="py-12 text-center text-xs text-muted">Loading chronological timeline…</div>
            ) : timelineEvents.length === 0 ? (
              <div className="py-12 text-center text-xs text-muted">
                No timeline events recorded yet. Run extraction on dated evidence to build the timeline.
              </div>
            ) : (
              <div className="relative border-l border-hairline ml-4 space-y-6 pl-6">
                {timelineEvents.map((ev) => (
                  <div key={ev.id} className="relative">
                    <div className="absolute -left-[31px] top-1.5 h-2.5 w-2.5 rounded-full bg-primary ring-4 ring-canvas" />
                    <div className="flex items-center gap-2.5">
                      <span className="font-mono text-xs text-muted">{ev.timestamp ? ev.timestamp.slice(0, 10) : "Undated"}</span>
                      <span className={`rounded-pill px-2.5 py-0.5 font-mono text-[10px] uppercase tracking-wider font-semibold ${getTimelinePillClass(ev.event_type)}`}>
                        {ev.event_type}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs text-body leading-relaxed">{ev.description}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: CONTRADICTIONS */}
        {activeTab === "contradictions" && (
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="border-b border-hairline pb-4">
              <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Cross-Source Contradictions</h2>
              <p className="text-xs text-muted">Automated discrepancy detection distinguishing semantic differences from direct factual conflicts</p>
            </div>

            {contradictionsStatus === "loading" ? (
              <div className="py-12 text-center text-xs text-muted">Scanning for conflicting assertions…</div>
            ) : contradictionsStatus !== "ready" ? (
              <div className="py-12 text-center text-xs text-muted">
                {contradictionsStatus === "error"
                  ? "Contradictions were not checked."
                  : "Not checked yet."}
              </div>
            ) : contradictions.length === 0 && !assertionsPresent ? (
              <div className="py-12 text-center text-xs text-muted">
                Extraction has not run. Contradictions have not been checked.
              </div>
            ) : contradictions.length === 0 ? (
              <div className="py-12 text-center text-xs text-muted">
                No contradictory assertions in the current claims.
              </div>
            ) : (
              <div className="space-y-4">
                {contradictions.map((con, idx) => (
                  <div key={idx} className="rounded-lg border border-hairline bg-canvas-soft p-5 text-xs space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-pill px-2.5 py-0.5 font-mono text-[10px] font-bold ${
                            con.type === "DIRECT_CONTRADICTION"
                              ? "bg-semantic-error/10 text-semantic-error border border-semantic-error/30"
                              : "bg-[#c08532]/15 text-[#c08532] border border-[#c08532]/40"
                          }`}
                        >
                          {con.type}
                        </span>
                        <span className="font-medium text-ink">{con.subject_name}</span>
                      </div>
                      <span className="font-mono text-muted">{con.predicate}</span>
                    </div>

                    <p className="text-ink">{con.explanation}</p>

                    <div className="grid gap-3 sm:grid-cols-2 pt-2 border-t border-hairline">
                      <div className="rounded-md border border-hairline bg-surface-card p-3.5">
                        <div className="text-[10px] font-mono text-muted">Assertion A</div>
                        <div className="font-mono text-sm font-semibold text-ink mt-1">
                          {con.claim_a.value || "No value"} {con.claim_a.unit || ""}
                        </div>
                        {con.claim_a.evidence_quote && (
                          <div className="mt-2 text-xs italic text-body">
                            &quot;{con.claim_a.evidence_quote}&quot;
                          </div>
                        )}
                      </div>
                      <div className="rounded-md border border-hairline bg-surface-card p-3.5">
                        <div className="text-[10px] font-mono text-muted">Assertion B</div>
                        <div className="font-mono text-sm font-semibold text-ink mt-1">
                          {con.claim_b.value || "No value"} {con.claim_b.unit || ""}
                        </div>
                        {con.claim_b.evidence_quote && (
                          <div className="mt-2 text-xs italic text-body">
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
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-hairline pb-4">
              <div>
                <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Forensic Wealth Reconciliation</h2>
                <p className="text-xs text-muted">Scenario reconstruction identifying UNRECONCILED_RESIDUAL wealth</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted">Audit Target:</span>
                <select
                  value={selectedEntityForFin}
                  onChange={(e) => setSelectedEntityForFin(e.target.value)}
                  className="rounded-md border border-hairline bg-canvas-soft px-3 py-1.5 text-xs text-ink outline-none focus:border-primary"
                >
                  {entities.map((e) => (
                    <option key={e.id} value={e.id}>{e.canonical_name} ({e.schema})</option>
                  ))}
                </select>
              </div>
            </div>

            {financialLoading ? (
              <div className="py-12 text-center text-xs text-muted">Computing forensic wealth ledger…</div>
            ) : !financialRecon ? (
              <div className="py-12 text-center text-xs text-muted">
                Select an audit target above to reconcile declared assets with documented transactions.
              </div>
            ) : (
              <div className="space-y-6">
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-xl font-mono font-bold text-ink">
                      ₹{(financialRecon.total_assets / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-muted uppercase mt-1">Total Documented Assets</div>
                  </div>
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-xl font-mono font-bold text-ink">
                      ₹{(financialRecon.total_liabilities / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-muted uppercase mt-1">Documented Liabilities</div>
                  </div>
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-xl font-mono font-bold text-semantic-success">
                      ₹{(financialRecon.net_worth / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-muted uppercase mt-1">Net Worth</div>
                  </div>
                  <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-center">
                    <div className="text-xl font-mono font-bold text-ink">
                      ₹{(financialRecon.unreconciled_residual / 10000000).toFixed(2)} Cr
                    </div>
                    <div className="text-[10px] text-muted uppercase mt-1">Unreconciled Residual</div>
                  </div>
                </div>

                <div className="rounded-lg border border-hairline bg-canvas-soft p-4 text-xs space-y-2">
                  <div className="font-semibold text-ink">Forensic Status: <span className="font-mono text-primary">{financialRecon.status}</span></div>
                  <p className="text-body">
                    Expected wealth computed from documented salary income (₹{(financialRecon.documented_income / 10000000).toFixed(2)} Cr) and documented borrowings (₹{(financialRecon.documented_borrowing / 10000000).toFixed(2)} Cr).
                  </p>
                  <div className="text-[11px] text-muted pt-2">
                    Evidence Footprint: {financialRecon.evidence_references.length} verified citation rows.
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 6: ENTITY RESOLUTION */}
        {activeTab === "resolution" && (
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="flex flex-wrap items-end justify-between gap-4 border-b border-hairline pb-4">
              <div>
                <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Duplicate & Alias Resolution</h2>
                <p className="text-xs text-muted">Exact identifiers can become one node. Similar names stay candidates until you merge them. Every merge records a reason and can be undone.</p>
              </div>
              <button
                type="button"
                onClick={onApplyIdentifiers}
                disabled={merging || resolutionStatus !== "ready"}
                className="rounded-md border border-hairline-strong bg-surface-card px-3.5 py-1.5 text-xs font-medium text-ink hover:bg-canvas-soft transition-colors disabled:opacity-50"
              >
                Merge shared identifiers
              </button>
            </div>

            {resolutionStatus === "loading" ? (
              <div className="py-12 text-center text-xs text-muted">Scanning entity resolution candidates…</div>
            ) : resolutionStatus !== "ready" ? (
              <div className="py-12 text-center text-xs text-muted">
                {resolutionStatus === "error"
                  ? "Duplicate candidates were not checked."
                  : "Not checked yet."}
              </div>
            ) : resolutionCandidates.length === 0 && !assertionsPresent ? (
              <div className="py-12 text-center text-xs text-muted">
                Extraction has not run. Duplicate candidates have not been checked.
              </div>
            ) : resolutionCandidates.length === 0 ? (
              <div className="py-12 text-center text-xs text-muted">
                No duplicate candidate pairs in the current entities.
              </div>
            ) : (
              <div className="space-y-4">
                {resolutionCandidates.map((cand, idx) => (
                  <div key={idx} className="rounded-lg border border-hairline bg-canvas-soft p-4 text-xs flex flex-wrap items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-3">
                        <span className="font-medium text-ink">{cand.entity_a_name}</span>
                        <span className="font-mono text-muted">↔</span>
                        <span className="font-medium text-ink">{cand.entity_b_name}</span>
                      </div>
                      <div className="text-body flex items-center gap-2">
                        <span className="font-mono text-primary">{cand.method}</span>
                        <span>•</span>
                        <span>{cand.reason}</span>
                        <span>•</span>
                        <span className="font-mono text-semantic-success">Score: {Math.round(cand.score * 100)}%</span>
                      </div>
                    </div>
                    {pendingMerge?.sourceId === cand.entity_b_id && pendingMerge.targetId === cand.entity_a_id ? (
                      <div className="flex max-w-md flex-col items-stretch gap-2">
                        <p className="text-body">
                          Merge {pendingMerge.sourceName} into {pendingMerge.targetName}? Claims and relationships move to {pendingMerge.targetName}. Reason: {pendingMerge.reason || pendingMerge.method || "investigator review"}. This can be undone.
                        </p>
                        <div className="flex flex-wrap gap-2">
                          <button
                            type="button"
                            onClick={() => onMerge(cand.entity_b_id, cand.entity_a_id)}
                            disabled={merging}
                            className="rounded-md bg-primary hover:bg-primary-active px-3.5 py-1.5 font-medium text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            {merging ? "Merging…" : `Merge into ${cand.entity_a_name}`}
                          </button>
                          <button
                            type="button"
                            onClick={() => setPendingMerge(null)}
                            disabled={merging}
                            className="rounded-md border border-hairline-strong bg-surface-card px-3.5 py-1.5 font-medium text-ink hover:bg-canvas-soft transition-colors disabled:opacity-50"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() =>
                          setPendingMerge({
                            sourceId: cand.entity_b_id,
                            targetId: cand.entity_a_id,
                            sourceName: cand.entity_b_name,
                            targetName: cand.entity_a_name,
                            method: cand.method,
                            reason: cand.reason,
                            score: cand.score,
                          })
                        }
                        className="rounded-md bg-primary hover:bg-primary-active px-3.5 py-1.5 font-medium text-white transition-colors"
                      >
                        Merge into {cand.entity_a_name}
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            {resolutionStatus === "ready" && mergeDecisions.length > 0 && (
              <div className="space-y-3 border-t border-hairline pt-4">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-muted">Recorded merges</h3>
                {mergeDecisions.map((decision) => (
                  <div key={decision.id} className="rounded-lg border border-hairline bg-canvas-soft p-4 text-xs flex flex-wrap items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="font-medium text-ink">
                        {decision.entity_a_name} into {decision.entity_b_name}
                      </div>
                      <div className="text-body">
                        <span className="font-mono text-primary">{decision.method}</span>
                        <span> · {decision.reason}</span>
                        <span> · {decision.decision === "reversed" ? "Undone" : "One node"}</span>
                      </div>
                    </div>
                    {decision.decision === "merged" && (
                      <button
                        type="button"
                        onClick={() => onUnmerge(decision.id)}
                        disabled={merging}
                        className="rounded-md border border-hairline-strong bg-surface-card px-3.5 py-1.5 font-medium text-ink hover:bg-canvas-soft transition-colors disabled:opacity-50"
                      >
                        Undo merge
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 7: EVIDENCE REPORT */}
        {activeTab === "report" && (
          <div className="rounded-lg border border-hairline bg-surface-card p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-hairline pb-4">
              <div>
                <h2 className="text-base font-semibold tracking-[-0.01em] text-ink">Evidence-Backed Investigation Report</h2>
                <p className="text-xs text-muted">Compiled with strict mode off. This is not a legal audit. Claims without an evidence row are still included.</p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={loadReport}
                  className="rounded-md border border-hairline-strong bg-surface-card px-4 py-2 text-xs font-medium text-ink hover:bg-canvas-soft transition-colors"
                >
                  Generate Report
                </button>
              </div>
            </div>

            {reportLoading ? (
              <div className="py-12 text-center text-xs text-muted">Compiling report…</div>
            ) : !report ? (
              <div className="py-12 text-center text-xs text-muted">
                Generate a report. Strict mode is off, so ungrounded claims are not rejected.
              </div>
            ) : (
              <div className="space-y-6">
                <div className="flex items-center gap-6 rounded-lg border border-hairline bg-canvas-soft p-4 text-xs">
                  <div>
                    <div className="text-[10px] text-muted uppercase">Citation Coverage</div>
                    <div className="text-xl font-mono font-bold text-ink">
                      {report.validation.total_claims === 0 ? "—" : `${report.citation_coverage_pct}%`}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted uppercase">Grounding check</div>
                    <div className="font-mono font-bold text-ink">
                      {report.validation.total_claims === 0
                        ? "No claims to check"
                        : report.validation.is_valid
                          ? "Each listed claim has an evidence row"
                          : "Some claims have no evidence row"}
                    </div>
                    <p className="mt-1 text-muted">Strict mode is off. This is not a legal audit.</p>
                  </div>
                </div>

                <div className="rounded-lg border border-hairline bg-canvas-soft p-6 text-xs text-ink font-mono whitespace-pre-wrap max-h-[500px] overflow-y-auto leading-relaxed">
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
