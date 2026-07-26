# Market Intelligence Pipeline

API-first evidence acquisition for market research.

## V1 closed loop

`keyword -> source adapter -> normalized evidence -> SQLite -> JSON/JSONL/CSV`

The first supported source is Apify through a configurable Actor. A PRAW adapter is included as a direct Reddit API alternative. Source-specific payloads are isolated behind adapters so future sources can be added without changing storage or exports.

## Quick start

```bash
cp .env.example .env
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"

mip ingest --query "AI tutoring" --source fixture --limit 10
mip export --format jsonl
mip export --format csv
pytest
```

## Live API modes

### Apify

Set `APIFY_TOKEN` and `APIFY_ACTOR_ID`. The actor input mapping can be adjusted in `src/mip/sources/apify.py` because individual Actors expose different input contracts.

```bash
mip ingest --query "AI tutoring" --source apify --limit 100
```

### Reddit API / PRAW

Set `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, and `REDDIT_USER_AGENT`.

```bash
mip ingest --query "AI tutoring" --source reddit --limit 100
```

## Design rules

- Preserve every original URL.
- Normalize source payloads before persistence.
- Deduplicate by stable evidence ID.
- Store raw metadata for traceability.
- Export without requiring any external service.
- Do not add LLM enrichment until ingestion, persistence, and export pass.


## Engineering evidence and provenance

- [Portfolio evidence](PORTFOLIO_EVIDENCE.md)
- [AI–human provenance](AI_HUMAN_PROVENANCE.md)
- [Release checklist](RELEASE_CHECKLIST.md)
