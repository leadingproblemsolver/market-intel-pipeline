from __future__ import annotations

from pathlib import Path

import pytest

from mip.pipeline import ingest
from mip.sources.fixture import FixtureSource
from mip.storage import EvidenceRepository


def test_fixture_ingestion_is_normalized_persisted_and_provenanced(tmp_path: Path) -> None:
    repository = EvidenceRepository(tmp_path / "evidence.db")
    items = ingest(FixtureSource(), repository, query="AI tutoring", limit=10)

    assert len(items) == 2
    assert all(item.id for item in items)
    assert all(str(item.url).startswith("https://") for item in items)

    stored = repository.all()
    assert len(stored) == 2
    assert {item["evidence_type"] for item in stored} == {"post", "comment"}

    runs = repository.runs()
    assert runs[0]["status"] == "succeeded"
    assert runs[0]["received_count"] == 2
    assert runs[0]["persisted_count"] == 2


def test_ingestion_is_idempotent(tmp_path: Path) -> None:
    repository = EvidenceRepository(tmp_path / "evidence.db")
    source = FixtureSource()

    ingest(source, repository, query="AI tutoring", limit=10)
    ingest(source, repository, query="AI tutoring", limit=10)

    assert len(repository.all()) == 2
    assert len(repository.runs()) == 2


def test_blank_query_is_rejected_before_source_call(tmp_path: Path) -> None:
    repository = EvidenceRepository(tmp_path / "evidence.db")
    with pytest.raises(ValueError, match="query cannot be blank"):
        ingest(FixtureSource(), repository, query="  ", limit=10)
    assert repository.runs() == []


def test_failed_source_run_is_recorded(tmp_path: Path) -> None:
    class BrokenSource:
        name = "broken"

        def search(self, query: str, limit: int):
            raise RuntimeError("provider unavailable")

    repository = EvidenceRepository(tmp_path / "evidence.db")
    with pytest.raises(RuntimeError, match="provider unavailable"):
        ingest(BrokenSource(), repository, query="x", limit=10)

    run = repository.runs()[0]
    assert run["status"] == "failed"
    assert "provider unavailable" in run["error"]


def test_duplicate_items_in_one_batch_are_collapsed(tmp_path: Path) -> None:
    class DuplicateSource:
        name = "duplicate"

        def search(self, query: str, limit: int):
            item = FixtureSource().search(query, limit=1)[0]
            return [item, item]

    repository = EvidenceRepository(tmp_path / "evidence.db")
    items = ingest(DuplicateSource(), repository, query="x", limit=10)
    assert len(items) == 1
    assert len(repository.all()) == 1
