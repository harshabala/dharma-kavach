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

