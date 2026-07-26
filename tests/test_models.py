from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from mip.models import EvidenceItem, RawEvidence


def raw(**overrides):
    payload = {
        "source": "fixture",
        "source_id": "1",
        "url": "HTTPS://EXAMPLE.COM/a#fragment",
        "evidence_type": "post",
        "title": "Title",
        "text": "Useful evidence",
        "search_query": "query",
    }
    payload.update(overrides)
    return RawEvidence(**payload)


def test_blank_evidence_is_rejected() -> None:
    with pytest.raises(ValidationError):
        raw(text="  ")


def test_evidence_id_is_stable_and_url_is_canonical() -> None:
    when = datetime(2026, 1, 1, tzinfo=UTC)
    one = EvidenceItem.from_raw(raw(), retrieved_at=when)
    two = EvidenceItem.from_raw(
        raw(url="https://example.com/a"),
        retrieved_at=when,
    )
    assert one.id == two.id
    assert str(one.url) == "https://example.com/a"
