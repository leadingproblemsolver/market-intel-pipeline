from __future__ import annotations

from datetime import UTC, datetime

import praw

from mip.models import RawEvidence


class RedditSource:
    name = "reddit"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        user_agent: str,
    ):
        if not client_id or not client_secret:
            raise ValueError("Reddit API credentials are required")
        if not user_agent.strip():
            raise ValueError("REDDIT_USER_AGENT is required")
        self.client = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent,
            check_for_async=False,
        )

    def search(self, query: str, limit: int) -> list[RawEvidence]:
        results: list[RawEvidence] = []
        for submission in self.client.subreddit("all").search(
            query,
            sort="relevance",
            time_filter="all",
            limit=limit,
        ):
            text = submission.selftext or submission.title
            results.append(
                RawEvidence(
                    source=self.name,
                    source_id=submission.id,
                    url=f"https://www.reddit.com{submission.permalink}",
                    evidence_type="post",
                    title=submission.title,
                    text=text,
                    author=str(submission.author) if submission.author else None,
                    score=submission.score,
                    created_at=datetime.fromtimestamp(
                        submission.created_utc,
                        tz=UTC,
                    ),
                    search_query=query,
                    metadata={
                        "subreddit": str(submission.subreddit),
                        "num_comments": submission.num_comments,
                    },
                )
            )
        return results
