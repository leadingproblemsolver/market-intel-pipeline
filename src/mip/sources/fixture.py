from mip.models import RawEvidence


class FixtureSource:
    """Offline source used for tests and first-run validation."""

    name = "fixture"

    def search(self, query: str, limit: int) -> list[RawEvidence]:
        samples = [
            RawEvidence(
                source="fixture",
                source_id="post-1",
                url="https://example.com/posts/1",
                evidence_type="post",
                title="AI tutor loses context",
                text="The tutor forgets earlier constraints and repeats generic advice.",
                author="sample_user",
                score=42,
                search_query=query,
                metadata={"community": "sample"},
            ),
            RawEvidence(
                source="fixture",
                source_id="comment-1",
                url="https://example.com/posts/1#comment-1",
                evidence_type="comment",
                text="I spend more time correcting the tutor than studying.",
                author="another_user",
                score=17,
                search_query=query,
                metadata={"parent_source_id": "post-1"},
            ),
        ]
        return samples[:limit]
