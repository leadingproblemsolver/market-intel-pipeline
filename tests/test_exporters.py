import csv
import json
from pathlib import Path

from mip.exporters import export_records


def test_jsonl_export_preserves_urls_and_metadata(tmp_path: Path) -> None:
    records = [
        {
            "id": "abc",
            "url": "https://example.com/1",
            "text": "Evidence",
            "metadata": {"kind": "post"},
        }
    ]
    path = export_records(records, tmp_path, "jsonl")
    payload = json.loads(path.read_text(encoding="utf-8").strip())

    assert payload["url"] == "https://example.com/1"
    assert payload["metadata"]["kind"] == "post"


def test_empty_csv_has_stable_header(tmp_path: Path) -> None:
    path = export_records([], tmp_path, "csv")
    rows = list(csv.reader(path.open(encoding="utf-8")))
    assert rows
    assert "id" in rows[0]
    assert "url" in rows[0]


def test_json_export_is_deterministic(tmp_path: Path) -> None:
    records = [{"b": 2, "a": 1, "metadata": {"z": 1, "a": 2}}]
    first = export_records(records, tmp_path, "json").read_bytes()
    second = export_records(records, tmp_path, "json").read_bytes()
    assert first == second
