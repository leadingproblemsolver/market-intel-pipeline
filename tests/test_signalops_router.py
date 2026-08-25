from __future__ import annotations

from mip.models import EvidenceItem, RawEvidence
from mip.signalops_router import build_clay_search_intent


def _evidence() -> EvidenceItem:
    return EvidenceItem.from_raw(
        RawEvidence(
            source="github",
            source_id="issue-123",
            url="https://github.com/example/repo/issues/123",
            evidence_type="issue",
            title="Repeated settlement failure",
            text="Agent session reports settled while continuation work remains.",
            author="operator",
            search_query="agent settlement continuation failure",
        )
    )


def test_builds_clay_compatible_filters_without_inference() -> None:
    item = _evidence()
    intent = build_clay_search_intent(
        artifact_id="driftguard-settlement-preflight",
        target_roles=["Engineering Manager", "Platform Engineer"],
        evidence=[item],
        industries=["Software Development"],
        sizes=["10", "50"],
        description_keywords=["agent", "developer tools"],
    )

    assert intent.clay_company_filters() == {
        "industries": ["Software Development"],
        "sizes": ["10", "50"],
        "description_keywords": ["agent", "developer tools"],
    }
    assert intent.clay_contact_filters() == {
        "job_title_keywords": ["Engineering Manager", "Platform Engineer"]
    }
    assert intent.evidence_ids == (item.id,)
    assert intent.evidence_urls == (str(item.url),)


def test_intent_key_is_stable_for_same_reviewed_inputs() -> None:
    item = _evidence()
    kwargs = dict(
        artifact_id="artifact-v1",
        target_roles=["Head of Operations"],
        evidence=[item],
        country_names=["United States"],
    )
    assert build_clay_search_intent(**kwargs).intent_key == build_clay_search_intent(**kwargs).intent_key


def test_requires_explicit_filters_and_roles() -> None:
    item = _evidence()
    try:
        build_clay_search_intent(artifact_id="x", target_roles=[], evidence=[item], industries=["Software Development"])
    except ValueError as exc:
        assert "target role" in str(exc)
    else:
        raise AssertionError("missing target roles must fail")

    try:
        build_clay_search_intent(artifact_id="x", target_roles=["Engineer"], evidence=[item])
    except ValueError as exc:
        assert "company search filter" in str(exc)
    else:
        raise AssertionError("missing company filters must fail")
