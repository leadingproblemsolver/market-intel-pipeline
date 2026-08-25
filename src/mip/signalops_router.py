"""Explicit Market Intel -> Clay/SignalOps routing handoff.

This module converts selected, already-normalized market evidence into a bounded
company/contact discovery intent. It does not call Clay, infer an ICP, send outreach,
or mutate a CRM. Every search filter and target role remains operator supplied.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Sequence

from .models import EvidenceItem


def _tuple(values: Sequence[str]) -> tuple[str, ...]:
    return tuple(str(value).strip() for value in values if str(value).strip())


@dataclass(frozen=True, slots=True)
class ClayCompanySearchIntent:
    artifact_id: str
    target_roles: tuple[str, ...]
    industries: tuple[str, ...] = ()
    sizes: tuple[str, ...] = ()
    country_names: tuple[str, ...] = ()
    description_keywords: tuple[str, ...] = ()
    technographics_vendors: tuple[str, ...] = ()
    technographics_products: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()
    evidence_urls: tuple[str, ...] = ()

    @property
    def intent_key(self) -> str:
        canonical = json.dumps(asdict(self), separators=(",", ":"), sort_keys=True)
        return sha256(canonical.encode("utf-8")).hexdigest()[:24]

    def clay_company_filters(self) -> dict[str, list[str]]:
        fields = {
            "industries": self.industries,
            "sizes": self.sizes,
            "country_names": self.country_names,
            "description_keywords": self.description_keywords,
            "technographics_vendors": self.technographics_vendors,
            "technographics_products": self.technographics_products,
        }
        return {key: list(values) for key, values in fields.items() if values}

    def clay_contact_filters(self) -> dict[str, list[str]]:
        return {"job_title_keywords": list(self.target_roles)}


def build_clay_search_intent(
    *,
    artifact_id: str,
    target_roles: Sequence[str],
    evidence: Sequence[EvidenceItem],
    industries: Sequence[str] = (),
    sizes: Sequence[str] = (),
    country_names: Sequence[str] = (),
    description_keywords: Sequence[str] = (),
    technographics_vendors: Sequence[str] = (),
    technographics_products: Sequence[str] = (),
) -> ClayCompanySearchIntent:
    """Create a deterministic, evidence-backed search intent for the Clay layer.

    Search filters are never derived from evidence text here. An operator or a separate
    reviewed market-analysis step must explicitly choose them. This keeps observed source
    evidence separate from market interpretation.
    """

    artifact = artifact_id.strip()
    roles = _tuple(target_roles)
    if not artifact:
        raise ValueError("artifact_id is required")
    if not roles:
        raise ValueError("at least one target role is required")
    if not evidence:
        raise ValueError("at least one evidence item is required")

    filter_groups = (
        _tuple(industries),
        _tuple(sizes),
        _tuple(country_names),
        _tuple(description_keywords),
        _tuple(technographics_vendors),
        _tuple(technographics_products),
    )
    if not any(filter_groups):
        raise ValueError("at least one explicit company search filter is required")

    return ClayCompanySearchIntent(
        artifact_id=artifact,
        target_roles=roles,
        industries=filter_groups[0],
        sizes=filter_groups[1],
        country_names=filter_groups[2],
        description_keywords=filter_groups[3],
        technographics_vendors=filter_groups[4],
        technographics_products=filter_groups[5],
        evidence_ids=tuple(item.id for item in evidence),
        evidence_urls=tuple(str(item.url) for item in evidence),
    )
