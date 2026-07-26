# Portfolio Evidence — Market Intelligence Pipeline

## Functional claim

A traceable API-first ingestion pipeline that normalizes external evidence, records provenance, rejects malformed data, and exports deterministic datasets.

## Engineering domain

Data engineering / ingestion / backend integrations

## Highest-signal surfaces

- provider contracts
- bounded retries
- provenance
- deduplication and deterministic export

## Reproduction commands

```bash
PYTHONPATH=src pytest -q
PYTHONPATH=src python scripts/smoke_test.py
python -m compileall -q src
```

## Validation completed in this upgrade

13 tests, smoke test, and Python compilation passed offline.

## Human competence evidence still required

- Complete one implementation/reconstruction sprint on a Tier-1 subsystem.
- Complete one evidence-led debugging sprint.
- Explain the end-to-end runtime flow without notes.
- Complete one bounded live modification and rerun verification.
- Record a deployment or production-like smoke test.

## Unverified or externally blocked

- Live Apify and Reddit provider calls require credentials and contract revalidation.
- Throughput and rate-limit behavior remain unbenchmarked.

## Claim discipline

Repository state and passing offline checks may be claimed. Live scale, adoption, resilience, latency, and production reliability may not be claimed until measured. See `AI_HUMAN_PROVENANCE.md`.
