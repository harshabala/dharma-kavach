from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.domain.enums import InvestigationStatus


class InvestigationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    target_entities: list[str] = Field(default_factory=list)
    research_questions: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("name must not be blank")
        return stripped


class InvestigationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    status: InvestigationStatus | None = None
    target_entities: list[str] | None = None
    research_questions: list[str] | None = None
    open_questions: list[str] | None = None


class InvestigationRead(BaseModel):
    id: UUID
    name: str
    description: str
    status: InvestigationStatus
    target_entities: list
    research_questions: list
    open_questions: list
    created_at: datetime
    updated_at: datetime
    evidence_count: int = 0
    entity_count: int = 0
    claim_count: int = 0

    model_config = {"from_attributes": True}
