from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Literal


ExportFormat = Literal["json", "jsonl", "csv"]
_DEFAULT_FIELDS = [
    "id",
    "source",
    "source_id",
    "url",
    "evidence_type",
    "title",
    "text",
    "author",
    "score",
    "created_at",
    "retrieved_at",
    "search_query",
    "metadata",
]


def export_records(
    records: list[dict],
    output_dir: Path,
    export_format: ExportFormat,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"evidence.{export_format}"

    if export_format == "json":
        path.write_text(
            json.dumps(records, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    elif export_format == "jsonl":
        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(
                    json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                )
    elif export_format == "csv":
        flattened = []
        for record in records:
            row = dict(record)
            row["metadata"] = json.dumps(
                row.get("metadata", {}),
                ensure_ascii=False,
                sort_keys=True,
            )
            flattened.append(row)
        fieldnames = sorted({key for row in flattened for key in row}) or _DEFAULT_FIELDS
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(flattened)
    else:
        raise ValueError(f"unsupported export format: {export_format}")

    return path
