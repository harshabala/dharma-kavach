export type Investigation = {
  id: string;
  name: string;
  description: string;
  status: string;
  target_entities: string[];
  research_questions: string[];
  open_questions: string[];
  created_at: string;
  updated_at: string;
  evidence_count: number;
  entity_count: number;
  claim_count: number;
};

export type Entity = {
  id: string;
  schema: string;
  canonical_name: string;
  aliases: string[];
};

export type Claim = {
  id: string;
  predicate: string;
  claim_status: string;
  value: string | null;
  evidence_id: string | null;
};

export type EvidenceItem = {
  id: string;
  document_id: string;
  quoted_span: string;
  page: number | null;
};

export type DocumentItem = {
  id: string;
  title: string;
  content_hash: string;
  extraction_status: string;
  mime_type: string | null;
};

export type ExtractSummary = {
  document_count: number;
  entity_count: number;
  claim_count: number;
  evidence_count: number;
  relationship_count: number;
  event_count: number;
};

export type ConnectedEntity = {
  relationship: string;
  entity_id: string;
  canonical_name: string;
  schema: string;
};

export type EvidenceGrounding = {
  evidence_id?: string;
  document_id?: string;
  document_title?: string;
  quoted_span?: string;
  page?: number;
  paragraph?: number;
};

export type SearchResultItem = {
  id: string;
  type: "entity" | "claim" | "document_chunk";
  title: string;
  snippet: string;
  score: number;
  match_reasons: string[];
  entity_id?: string;
  schema?: string;
  claim_id?: string;
  predicate?: string;
  claim_status?: string;
  document_id?: string;
  chunk_id?: string;
  connected_entities: ConnectedEntity[];
  evidence?: EvidenceGrounding;
};

export type SearchResponse = {
  query: string;
  total: number;
  results: SearchResultItem[];
  facet_counts: Record<string, number>;
};

const browserBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function apiBase() {
  if (typeof window === "undefined") {
    return process.env.API_URL || browserBase;
  }
  return browserBase;
}

async function json<T>(path: string, init?: RequestInit, failed?: string): Promise<T> {
  const res = await fetch(`${apiBase()}${path}`, { cache: "no-store", ...init });
  if (!res.ok) {
    if (failed) throw new Error(failed);
    const detail = await res.text();
    throw new Error(detail || res.statusText);
  }
  return res.json();
}

function postJson<T>(path: string, body: unknown, failed?: string): Promise<T> {
  return json<T>(
    path,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
    failed,
  );
}

export function listInvestigations(): Promise<Investigation[]> {
  return json("/api/investigations", undefined, "failed to list investigations");
}

export function getInvestigation(id: string): Promise<Investigation> {
  return json(`/api/investigations/${id}`, undefined, "investigation not found");
}

export function createInvestigation(payload: {
  name: string;
  description?: string;
  target_entities?: string[];
}): Promise<Investigation> {
  return postJson("/api/investigations", payload, "failed to create investigation");
}

export function listEntities(id: string) {
  return json<Entity[]>(`/api/investigations/${id}/entities`);
}

export function listClaims(id: string) {
  return json<Claim[]>(`/api/investigations/${id}/claims`);
}

export function listEvidence(id: string) {
  return json<EvidenceItem[]>(`/api/investigations/${id}/evidence`);
}

export function listDocuments(id: string) {
  return json<DocumentItem[]>(`/api/investigations/${id}/documents`);
}

export function createEntity(id: string, payload: { schema: string; canonical_name: string }) {
  return postJson<Entity>(`/api/investigations/${id}/entities`, payload);
}

export function extractInvestigation(id: string) {
  return json<ExtractSummary>(`/api/investigations/${id}/extract`, { method: "POST" });
}

export function ingestFile(id: string, file: File) {
  const body = new FormData();
  body.append("file", file);
  return json<DocumentItem>(
    `/api/investigations/${id}/ingest/file`,
    { method: "POST", body },
    "ingest failed",
  );
}

export function searchInvestigation(
  id: string,
  query: string,
  type?: string,
): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query });
  if (type && type !== "all") {
    params.set("type", type);
  }
  return json<SearchResponse>(
    `/api/investigations/${id}/search?${params.toString()}`,
    undefined,
    "search failed",
  );
}



export type GraphNode = {
  id: string;
  canonical_name: string;
  schema: string;
  aliases: string[];
  properties: Record<string, unknown>;
};

export type GraphEdge = {
  id: string;
  subject_id: string;
  predicate: string;
  object_id: string;
  confidence: number | null;
  status: string;
  evidence_ids: string[];
  valid_from: string | null;
  valid_to: string | null;
};

export type GraphData = {
  nodes: GraphNode[];
  edges: GraphEdge[];
};

export type TimelineEvent = {
  id: string;
  timestamp: string | null;
  event_type: string;
  description: string;
  entity_ids: string[];
  source: string;
};

export type ContradictionItem = {
  type: string;
  severity: "INFO" | "MEDIUM" | "HIGH";
  subject_id: string | null;
  subject_name: string;
  predicate: string;
  explanation: string;
  is_independent_sources: boolean;
  claim_a: {
    id: string;
    value?: string;
    unit?: string;
    date?: string;
    evidence_quote?: string;
    source_id?: string;
  };
  claim_b: {
    id: string;
    value?: string;
    unit?: string;
    date?: string;
    evidence_quote?: string;
    source_id?: string;
  };
};

export type FinancialReconciliation = {
  entity_id: string;
  entity_name: string;
  total_assets: number;
  total_liabilities: number;
  net_worth: number;
  documented_income: number;
  documented_borrowing: number;
  documented_expenditure: number;
  expected_wealth: number;
  unreconciled_residual: number;
  status: string;
  evidence_references: string[];
};

export type ResolutionCandidate = {
  entity_a_id: string;
  entity_b_id: string;
  entity_a_name: string;
  entity_b_name: string;
  score: number;
  method: string;
  reason: string;
};

export type MergeDecision = {
  id: string;
  entity_a_id: string;
  entity_b_id: string;
  entity_a_name: string;
  entity_b_name: string;
  score: number | null;
  method: string;
  reason: string;
  decision: string;
  reviewer: string | null;
  reversed_at: string | null;
};

export type InvestigationReport = {
  investigation_id: string;
  investigation_title: string;
  citation_coverage_pct: number;
  markdown: string;
  html: string;
  validation: {
    is_valid: boolean;
    total_claims: number;
    grounded_claims: number;
    citation_coverage_pct: number;
    unsupported_claims: Array<{ claim_id: string; predicate: string; value: string; reason: string }>;
  };
};

export function getGraph(id: string, params?: { root_entity_id?: string; max_hops?: number; min_confidence?: number; evidence_only?: boolean }): Promise<GraphData> {
  const query = new URLSearchParams();
  if (params?.root_entity_id) query.set("root_entity_id", params.root_entity_id);
  if (params?.max_hops) query.set("max_hops", String(params.max_hops));
  if (params?.min_confidence) query.set("min_confidence", String(params.min_confidence));
  if (params?.evidence_only) query.set("evidence_only", "true");
  const qs = query.toString();
  return json<GraphData>(`/api/investigations/${id}/graph${qs ? `?${qs}` : ""}`);
}

export function getTimeline(id: string, entity_id?: string): Promise<TimelineEvent[]> {
  const qs = entity_id ? `?entity_id=${entity_id}` : "";
  return json<TimelineEvent[]>(`/api/investigations/${id}/timeline${qs}`);
}

export function getContradictions(id: string): Promise<ContradictionItem[]> {
  return json<ContradictionItem[]>(`/api/investigations/${id}/contradictions`);
}

export function getFinancialReconciliation(id: string, entity_id: string): Promise<FinancialReconciliation> {
  return json<FinancialReconciliation>(`/api/investigations/${id}/financial/reconciliation?entity_id=${entity_id}`);
}

export function getResolutionCandidates(id: string): Promise<ResolutionCandidate[]> {
  return json<ResolutionCandidate[]>(`/api/investigations/${id}/resolution/candidates`);
}

export function mergeEntities(
  id: string,
  source_id: string,
  target_id: string,
  explanation?: { method?: string; reason?: string; score?: number },
): Promise<Entity> {
  return postJson<Entity>(`/api/investigations/${id}/resolution/merge`, {
    source_entity_id: source_id,
    target_entity_id: target_id,
    method: explanation?.method,
    reason: explanation?.reason,
    score: explanation?.score,
  });
}

export function getMergeDecisions(id: string): Promise<MergeDecision[]> {
  return json<MergeDecision[]>(`/api/investigations/${id}/resolution/matches`);
}

export function unmergeEntities(id: string, match_id: string): Promise<Entity> {
  return postJson<Entity>(`/api/investigations/${id}/resolution/unmerge`, { match_id });
}

export function applyIdentifierMerges(id: string): Promise<MergeDecision[]> {
  return json<MergeDecision[]>(`/api/investigations/${id}/resolution/apply-identifiers`, {
    method: "POST",
  });
}

export function getReport(id: string, strict: boolean = false): Promise<InvestigationReport> {
  return json<InvestigationReport>(`/api/investigations/${id}/report?strict=${strict}`);
}
