"""Configurable Apify Actor adapter with bounded retry and payload rejection."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import time
from typing import Any, Callable

import httpx
from pydantic import ValidationError as PydanticValidationError

from mip.models import RawEvidence


class SourcePayloadError(ValueError):
    """Raised when an upstream source returns an unusable contract."""


class ApifySource:
    """Generic Apify Actor adapter.

    Actor input contracts differ. Query and limit fields, plus a static input
    template, are therefore configurable and remain isolated in this adapter.
    """

    name = "apify"

    def __init__(
        self,
        token: str,
        actor_id: str,
        *,
        timeout_seconds: float = 120.0,
        max_attempts: int = 3,
        query_field: str = "searchQueries",
        limit_field: str = "maxItems",
        input_template: dict[str, Any] | None = None,
        strict_payloads: bool = False,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not token or not actor_id:
            raise ValueError("APIFY_TOKEN and APIFY_ACTOR_ID are required")
        if max_attempts < 1 or max_attempts > 6:
            raise ValueError("max_attempts must be within 1..6")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self.token = token
        self.actor_id = actor_id
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max_attempts
        self.query_field = query_field.strip()
        self.limit_field = limit_field.strip()
        self.input_template = input_template or {}
        self.strict_payloads = strict_payloads
        self.transport = transport
        self.sleep = sleep
        self.last_rejections: list[dict[str, Any]] = []

    def _actor_input(self, query: str, limit: int) -> dict[str, Any]:
        actor_input = deepcopy(self.input_template)
        actor_input[self.query_field] = [query]
        actor_input[self.limit_field] = limit
        return actor_input

    def _post(self, endpoint: str, actor_input: dict[str, Any]) -> httpx.Response:
        last_error: Exception | None = None
        with httpx.Client(
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            for attempt in range(1, self.max_attempts + 1):
                try:
                    response = client.post(
                        endpoint,
                        headers={"Authorization": f"Bearer {self.token}"},
                        json=actor_input,
                    )
                    if response.status_code not in {408, 429, 500, 502, 503, 504}:
                        response.raise_for_status()
                        return response
                    response.raise_for_status()
                except (httpx.HTTPStatusError, httpx.TransportError) as exc:
                    last_error = exc
                    if attempt == self.max_attempts:
                        break
                    retry_after = None
                    if isinstance(exc, httpx.HTTPStatusError):
                        retry_after = exc.response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 0.25 * 2 ** (attempt - 1)
                    self.sleep(min(delay, 4.0))
        raise SourcePayloadError(
            f"Apify request failed after {self.max_attempts} attempts: {last_error}"
        ) from last_error

    def search(self, query: str, limit: int) -> list[RawEvidence]:
        endpoint = (
            f"https://api.apify.com/v2/acts/{self.actor_id}"
            "/run-sync-get-dataset-items"
        )
        response = self._post(endpoint, self._actor_input(query, limit))
        payload = response.json()
        if not isinstance(payload, list):
            raise SourcePayloadError("expected Apify dataset items to be a JSON list")

        self.last_rejections = []
        results: list[RawEvidence] = []
        for index, item in enumerate(payload[:limit]):
            if not isinstance(item, dict):
                issue = {"index": index, "reason": "item is not an object"}
                self.last_rejections.append(issue)
                if self.strict_payloads:
                    raise SourcePayloadError(str(issue))
                continue
            try:
                results.append(self._normalize(item, query))
            except (PydanticValidationError, ValueError, TypeError) as exc:
                issue = {"index": index, "reason": str(exc)}
                self.last_rejections.append(issue)
                if self.strict_payloads:
                    raise SourcePayloadError(str(issue)) from exc
        return results

    def _normalize(self, item: dict[str, Any], query: str) -> RawEvidence:
        url = item.get("url") or item.get("postUrl") or item.get("permalink")
        if url and str(url).startswith("/"):
            url = f"https://www.reddit.com{url}"
        if not url:
            raise ValueError("source item has no URL")

        text = (
            item.get("body")
            or item.get("selftext")
            or item.get("text")
            or item.get("title")
            or ""
        )
        evidence_type = "comment" if item.get("commentId") else "post"

        created_at = item.get("createdAt") or item.get("created_at")
        parsed_created_at = None
        if isinstance(created_at, str):
            try:
                parsed_created_at = datetime.fromisoformat(
                    created_at.replace("Z", "+00:00")
                )
            except ValueError:
                parsed_created_at = None

        source_id = item.get("commentId") or item.get("postId") or item.get("id")
        return RawEvidence(
            source=str(item.get("source") or self.name),
            source_id=str(source_id) if source_id is not None else str(url),
            url=str(url),
            evidence_type=evidence_type,
            title=item.get("title"),
            text=str(text),
            author=item.get("author") or item.get("username"),
            score=item.get("score") if item.get("score") is not None else item.get("upVotes"),
            created_at=parsed_created_at,
            search_query=query,
            metadata=item,
        )
