"""Provider-neutral evidence contracts."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any, Literal
from urllib.parse import urlparse, urlunparse

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


EvidenceType = Literal[
    "post",
    "comment",
    "issue",
    "review",
    "article",
    "transcript",
    "unknown",
]


def canonical_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("evidence URL must be an absolute http(s) URL")
    return urlunparse(
        parsed._replace(
            scheme=parsed.scheme.lower(),
            netloc=parsed.netloc.lower(),
            fragment="",
        )
    )


class RawEvidence(BaseModel):
    """One source record after adapter-level normalization."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source: str
    source_id: str | None = None
    url: HttpUrl
    evidence_type: EvidenceType = "unknown"
    title: str | None = None
    text: str
    author: str | None = None
    score: int | float | None = None
    created_at: datetime | None = None
    search_query: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source", "search_query")
    @classmethod
    def required_string(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("value cannot be blank")
        return value.strip()

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("evidence text cannot be blank")
        return value

    @field_validator("author", "source_id", mode="before")
    @classmethod
    def empty_optional_strings_become_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class EvidenceItem(RawEvidence):
    """Durable evidence record with deterministic identity and retrieval time."""

    id: str
    retrieved_at: datetime

    @classmethod
    def from_raw(
        cls,
        raw: RawEvidence,
        *,
        retrieved_at: datetime | None = None,
    ) -> "EvidenceItem":
        normalized_url = canonical_url(str(raw.url))
        canonical = {
            "source": raw.source.lower().strip(),
            "source_id": raw.source_id,
            "url": normalized_url,
            "evidence_type": raw.evidence_type,
        }
        digest = hashlib.sha256(
            json.dumps(canonical, sort_keys=True).encode("utf-8")
        ).hexdigest()[:24]
        payload = raw.model_dump()
        payload["url"] = normalized_url
        return cls(
            **payload,
            id=digest,
            retrieved_at=retrieved_at or datetime.now(UTC),
        )
