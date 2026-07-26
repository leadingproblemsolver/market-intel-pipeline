from __future__ import annotations

import json
import sys
from typing import Annotated, Literal

import typer

from mip.config import settings
from mip.exporters import export_records
from mip.pipeline import ingest as run_ingest
from mip.sources.apify import ApifySource
from mip.sources.fixture import FixtureSource
from mip.sources.reddit import RedditSource
from mip.storage import EvidenceRepository

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _source(name: str):
    if name == "fixture":
        return FixtureSource()
    if name == "apify":
        return ApifySource(
            token=settings.apify_token or "",
            actor_id=settings.apify_actor_id or "",
            query_field=settings.apify_query_field,
            limit_field=settings.apify_limit_field,
            input_template=settings.apify_input_template(),
            max_attempts=settings.apify_max_attempts,
        )
    if name == "reddit":
        return RedditSource(
            client_id=settings.reddit_client_id or "",
            client_secret=settings.reddit_client_secret or "",
            user_agent=settings.reddit_user_agent,
        )
    raise typer.BadParameter(f"unsupported source: {name}")


def _emit(payload: object) -> None:
    typer.echo(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True))


@app.command()
def ingest(
    query: Annotated[str, typer.Option(help="Market research query")],
    source: Annotated[
        Literal["fixture", "apify", "reddit"],
        typer.Option(help="Evidence source adapter"),
    ] = "fixture",
    limit: Annotated[int, typer.Option(min=1, max=10_000)] = 100,
) -> None:
    repository = EvidenceRepository(settings.mip_database_path)
    try:
        adapter = _source(source)
        items = run_ingest(adapter, repository, query=query, limit=limit)
        payload = {
            "source": source,
            "query": query,
            "received_and_persisted": len(items),
            "stats": repository.stats(),
        }
        rejections = getattr(adapter, "last_rejections", None)
        if rejections:
            payload["rejected_source_items"] = rejections
        _emit(payload)
    except Exception as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=2) from exc


@app.command("export")
def export_command(
    format: Annotated[
        Literal["json", "jsonl", "csv"],
        typer.Option("--format", help="Portable output format"),
    ] = "jsonl",
) -> None:
    repository = EvidenceRepository(settings.mip_database_path)
    path = export_records(repository.all(), settings.mip_export_dir, format)
    _emit({"format": format, "output": str(path)})


@app.command()
def stats() -> None:
    repository = EvidenceRepository(settings.mip_database_path)
    _emit({"stats": repository.stats(), "runs": repository.runs()})


@app.command()
def doctor() -> None:
    checks = {
        "database_parent_writable": settings.mip_database_path.parent.exists()
        or settings.mip_database_path.parent.parent.exists(),
        "export_parent_writable": settings.mip_export_dir.exists()
        or settings.mip_export_dir.parent.exists(),
        "apify_configured": bool(settings.apify_token and settings.apify_actor_id),
        "reddit_configured": bool(
            settings.reddit_client_id
            and settings.reddit_client_secret
            and settings.reddit_user_agent
        ),
    }
    _emit({"status": "ok", "checks": checks})


if __name__ == "__main__":
    app()
