from __future__ import annotations

from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SearchResultType(str, Enum):
    ENTITY = "entity"
    CLAIM = "claim"
    DOCUMENT_CHUNK = "document_chunk"


class ConnectedEntity(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    relationship: str
    entity_id: UUID
    canonical_name: str
    entity_schema: str = Field(
        default="UNKNOWN",
        validation_alias="schema",
        serialization_alias="schema",
    )


class EvidenceGrounding(BaseModel):
    evidence_id: UUID | None = None
    document_id: UUID | None = None
    document_title: str | None = None
    quoted_span: str | None = None
    page: int | None = None
    paragraph: int | None = None


class SearchResultItem(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    type: SearchResultType
    title: str
    snippet: str
    score: float
    match_reasons: list[str] = Field(default_factory=list)

    # Typed attributes
    entity_id: UUID | None = None
    entity_schema: str | None = Field(
        default=None,
        validation_alias="schema",
        serialization_alias="schema",
    )
    claim_id: UUID | None = None
    predicate: str | None = None
    claim_status: str | None = None
    document_id: UUID | None = None
    chunk_id: UUID | None = None

    # Graph 1-hop connections
    connected_entities: list[ConnectedEntity] = Field(default_factory=list)

    # Evidence grounding
    evidence: EvidenceGrounding | None = None


class SearchResponse(BaseModel):
    query: str
    total: int
    results: list[SearchResultItem]
    facet_counts: dict[str, int] = Field(default_factory=dict)
