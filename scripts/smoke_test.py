from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mip.exporters import export_records
from mip.pipeline import ingest
from mip.sources.fixture import FixtureSource
from mip.storage import EvidenceRepository


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    repository = EvidenceRepository(root / "evidence.db")
    items = ingest(FixtureSource(), repository, query="AI tutoring", limit=10)
    output = export_records(repository.all(), root / "exports", "jsonl")
    assert len(items) == 2
    assert output.exists()
    print(
        json.dumps(
            {
                "status": "PASS",
                "items": len(items),
                "runs": repository.runs(),
                "export": str(output),
            },
            indent=2,
        )
    )
