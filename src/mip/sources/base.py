"""Source adapter contract."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from mip.models import RawEvidence


@runtime_checkable
class EvidenceSource(Protocol):
    name: str

    def search(self, query: str, limit: int) -> list[RawEvidence]:
        """Return source-native results normalized into RawEvidence."""
