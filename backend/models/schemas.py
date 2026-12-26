from typing import Any

from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    question: str = Field(min_length=8, max_length=500)
    limit: int = Field(default=12, ge=1, le=30)


class LiteratureSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    limit: int = Field(default=12, ge=1, le=30)


class PapersRequest(BaseModel):
    papers: list[dict[str, Any]] = Field(min_length=1, max_length=20)


class ValidationRequest(BaseModel):
    premise: str = Field(min_length=3, max_length=4000)
    hypothesis: str = Field(min_length=3, max_length=4000)


class ReportRequest(BaseModel):
    session_id: str


class DeleteHistoryRequest(BaseModel):
    session_id: str


class ContactRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=6, max_length=254)
    organization: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=10, max_length=4000)
