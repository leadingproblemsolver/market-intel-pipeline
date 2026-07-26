"""Source-independent ingestion orchestration."""

from __future__ import annotations

from mip.models import EvidenceItem
from mip.sources.base import EvidenceSource
from mip.storage import EvidenceRepository


def ingest(
    source: EvidenceSource,
    repository: EvidenceRepository,
    query: str,
    limit: int,
) -> list[EvidenceItem]:
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("query cannot be blank")
    if limit < 1 or limit > 10_000:
        raise ValueError("limit must be within 1..10000")

    source_name = getattr(source, "name", source.__class__.__name__.lower())
    run_id = repository.start_run(source_name, normalized_query, limit)
    received = 0
    try:
        raw_items = source.search(query=normalized_query, limit=limit)
        received = len(raw_items)
        unique: dict[str, EvidenceItem] = {}
        for raw in raw_items:
            item = EvidenceItem.from_raw(raw)
            unique[item.id] = item
        items = list(unique.values())
        persisted = repository.upsert_many(items)
        repository.finish_run(
            run_id,
            received_count=received,
            persisted_count=persisted,
        )
        return items
    except Exception as exc:
        repository.finish_run(
            run_id,
            received_count=received,
            persisted_count=0,
            error=str(exc),
        )
        raise
