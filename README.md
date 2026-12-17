# EarthObservatory

Independent, reproducible planetary weather and climate research. Compare observations, reanalyses, operational forecasts and climate projections without conflating them. No predetermined scientific outcome.

**Status:** research foundation only; no ingestion, deployment or replication has yet been executed.

- [Master roadmap](docs/ROADMAP.md)
- [Source catalog](research/sources.tsv)
- [Study registry](research/studies.tsv)
- [Scientific methodology](research/PROTOCOL.md)
- [Technology reuse plan](docs/REUSE.md)

## Step 02 — data access audit

- [Audit findings](research/STEP02.md)
- [Source access and terms](research/access.tsv)
- [Provenance graph](research/lineage.tsv)
- [Bounded retrieval script](scripts/probe_sources.py)
- [GitHub Actions evidence](../../actions)

Documentation audit complete for initial selection; actual sample qualification pending. No scientific results or live ingestion claimed.

## Step 03 — numerical contract

[Mathematical standards](research/STEP03.md) · [Reference numerical engine](earthobs/metrics.py) · [Tests](tests/test_metrics.py) · [Real-data pilot](scripts/hadcrut_pilot.py)

Step 03 implementation submitted; hosted test results pending. Step 02 bounded probe passed for four data files and one metadata record; remaining source families are not qualified.
