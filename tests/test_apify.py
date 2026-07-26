from __future__ import annotations

import json

import httpx
import pytest

from mip.sources.apify import ApifySource, SourcePayloadError


def test_apify_input_contract_is_configurable_and_invalid_items_are_rejected() -> None:
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["authorization"] = request.headers.get("Authorization")
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json=[
                {
                    "postId": "p1",
                    "permalink": "/r/sre/comments/p1",
                    "title": "Repeated incident",
                    "selftext": "We repeat the same first checks.",
                    "score": 12,
                },
                {"title": "missing url"},
            ],
        )

    source = ApifySource(
        "token",
        "actor",
        query_field="queries",
        limit_field="maxResults",
        input_template={"sort": "new"},
        transport=httpx.MockTransport(handler),
        sleep=lambda _: None,
    )
    items = source.search("incident memory", 10)

    assert captured["authorization"] == "Bearer token"
    assert captured["payload"] == {
        "sort": "new",
        "queries": ["incident memory"],
        "maxResults": 10,
    }
    assert len(items) == 1
    assert items[0].source_id == "p1"
    assert source.last_rejections[0]["index"] == 1


def test_apify_retries_transient_failure() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, text="temporary")
        return httpx.Response(
            200,
            json=[{"id": "1", "url": "https://example.com/1", "text": "ok"}],
        )

    source = ApifySource(
        "token",
        "actor",
        max_attempts=2,
        transport=httpx.MockTransport(handler),
        sleep=lambda _: None,
    )
    assert len(source.search("x", 1)) == 1
    assert attempts == 2


def test_apify_strict_payload_mode_fails_fast() -> None:
    source = ApifySource(
        "token",
        "actor",
        strict_payloads=True,
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=[{}])),
        sleep=lambda _: None,
    )
    with pytest.raises(SourcePayloadError):
        source.search("x", 1)
