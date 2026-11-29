from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums import ClaimStatus, EntitySchema, HypothesisStatus, SourceType


class EntityCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    entity_schema: EntitySchema = Field(default=EntitySchema.PERSON, alias="schema")
    canonical_name: str = Field(min_length=1, max_length=512)
    aliases: list[str] = Field(default_factory=list)
    properties: dict = Field(default_factory=dict)
    identifiers: list[dict] = Field(default_factory=list)

    @field_validator("canonical_name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("canonical_name must not be blank")
        return stripped


class EntityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: UUID
    investigation_id: UUID | None
    entity_schema: str = Field(validation_alias="schema", serialization_alias="schema")
    canonical_name: str
    aliases: list
    properties: dict
    created_at: datetime
    updated_at: datetime


class EntityMergeRequest(BaseModel):
    source_entity_id: UUID
    target_entity_id: UUID
    method: str = "MANUAL"
    reason: str | None = None
    score: float | None = None


class EntityUnmergeRequest(BaseModel):
    match_id: UUID


class SourceCreate(BaseModel):
    url: str | None = None
    canonical_url: str | None = None
    domain: str | None = None
    publisher: str | None = None
    author: str | None = None
    source_type: SourceType = SourceType.WEB
    primary_source: bool = False
    content_hash: str | None = None
    derived_from_id: UUID | None = None
    duplicate_of_id: UUID | None = None


class SourceRead(BaseModel):
    id: UUID
    investigation_id: UUID | None
    url: str | None
    canonical_url: str | None
    domain: str | None
    publisher: str | None
    author: str | None
    source_type: str
    primary_source: bool
    content_hash: str | None
    derived_from_id: UUID | None
    duplicate_of_id: UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentCreate(BaseModel):
    source_id: UUID | None = None
    title: str = ""
    document_type: str = "UNKNOWN"
    mime_type: str | None = None
    content_hash: str = Field(min_length=1, max_length=64)
    storage_uri: str = Field(min_length=1)
    language: str | None = None
    page_count: int | None = None


class ChunkRead(BaseModel):
    id: UUID
    document_id: UUID
    page: int | None
    paragraph: int | None
    position: int
    text: str

    model_config = {"from_attributes": True}


class UrlIngest(BaseModel):
    url: str


class ExtractSummary(BaseModel):
    document_count: int
    entity_count: int
    claim_count: int
    evidence_count: int
    relationship_count: int
    event_count: int


class DocumentRead(BaseModel):
    id: UUID
    investigation_id: UUID | None
    source_id: UUID | None
    title: str
    document_type: str
    mime_type: str | None
    content_hash: str
    storage_uri: str
    language: str | None
    extraction_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class EvidenceCreate(BaseModel):
    document_id: UUID
    quoted_span: str = Field(min_length=1)
    page: int | None = None
    paragraph: int | None = None
    char_start: int | None = None
    char_end: int | None = None
    extraction_method: str = "manual"
    model: str | None = None

    @field_validator("quoted_span")
    @classmethod
    def span_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("quoted_span must not be blank")
        return stripped


class EvidenceRead(BaseModel):
    id: UUID
    document_id: UUID
    quoted_span: str
    page: int | None
    paragraph: int | None
    char_start: int | None
    char_end: int | None
    extraction_method: str
    model: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ClaimCreate(BaseModel):
    subject_entity_id: UUID | None = None
    predicate: str = Field(min_length=1, max_length=128)
    object_entity_id: UUID | None = None
    value: str | None = None
    unit: str | None = None
    date: str | None = None
    claim_status: ClaimStatus = ClaimStatus.UNKNOWN
    source_id: UUID | None = None
    evidence_id: UUID | None = None
    confidence: float | None = None


class ClaimRead(BaseModel):
    id: UUID
    investigation_id: UUID | None
    subject_entity_id: UUID | None
    predicate: str
    object_entity_id: UUID | None
    value: str | None
    unit: str | None
    date: str | None
    claim_status: str
    source_id: UUID | None
    evidence_id: UUID | None
    confidence: float | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RelationshipCreate(BaseModel):
    subject_id: UUID
    predicate: str = Field(min_length=1, max_length=128)
    object_id: UUID
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    observed_at: datetime | None = None
    status: str = "REPORTED"
    confidence: float | None = None
    source_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class RelationshipRead(BaseModel):
    id: UUID
    investigation_id: UUID | None
    subject_id: UUID
    predicate: str
    object_id: UUID
    valid_from: datetime | None
    valid_to: datetime | None
    observed_at: datetime | None
    status: str
    confidence: float | None
    source_ids: list
    evidence_ids: list
    created_at: datetime

    model_config = {"from_attributes": True}


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    timestamp: datetime | None = None
    location: str | None = None
    actors: list = Field(default_factory=list)
    entity_ids: list = Field(default_factory=list)
    amount: Decimal | None = None
    currency: str | None = None
    description: str = ""
    source_ids: list = Field(default_factory=list)
    evidence_ids: list = Field(default_factory=list)


class EventRead(BaseModel):
    id: UUID
    investigation_id: UUID | None
    event_type: str
    timestamp: datetime | None
    location: str | None
    amount: Decimal | None
    currency: str | None
    description: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HypothesisCreate(BaseModel):
    statement: str = Field(min_length=1)
    type: str = "GENERAL"


class HypothesisRead(BaseModel):
    id: UUID
    investigation_id: UUID
    statement: str
    type: str
    status: HypothesisStatus
    confidence: float | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
