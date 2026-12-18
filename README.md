# EarthObservatory

Independent, reproducible planetary weather and climate research. Compare observations, reanalyses, operational forecasts and climate projections without conflating them. No predetermined scientific outcome.

**Status:** bounded research ingestion and reproducibility gates through Step 08 passed. Production deployment and full scientific replication remain unqualified.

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

## Step 04 — reuse qualification and Netlify target

[Portfolio extraction](docs/STEP04.md) · [Netlify architecture](docs/DEPLOYMENT.md) · [Integration contracts](earthobs/contracts.py)

Step 03: 15/15 tests and actual HadCRUT pilot passed, run 50175209377. Step 04: original pattern adapters submitted; validation pending. No external runtime connected or deployed. Step 02 remains partially qualified.

## Step 05 — archive and CPU infrastructure

[Archive design and gate](docs/STEP05.md) · [Archive engine](earthobs/archive.py) · [Distributed runner](.github/workflows/step05-archive.yml)

Step 04 hosted reference qualification passed 26/26 tests. Owner deferred outstanding Step 02 data access work. Step 05 bounded archive and distributed CPU gate passed: 34 tests, four hosted jobs, real HadCRUT backup/restore and exact independent replay. Production storage provisioning remains open. Evidence: [run 50212883591](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50212883591).

## Step 06 — live ingestion

[Live data methods and gate](docs/STEP06.md) · [Ingestion runner](.github/workflows/step06-live.yml)

Worldwide station observations and US/European 6-hour global model temperature fields; bounded hosted gate passed (41 tests; 4,918 recent observations; two full global model fields; independent archive replay). No scheduled public feed deployed yet.

## Step 07 — historical ingestion

[Historical methods](docs/STEP07.md) · [Historical runner](.github/workflows/step07-history.yml). Bounded qualification passed: 48 tests, six qualified stations across four countries, RSS and NCEP R1, independent archive replay. [Run 50214203477](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50214203477). Two station candidates remain held; not a complete historical archive.

## Step 08 — ocean, solar, cryosphere and paleoclimate

[Methods and qualification gate](docs/STEP08.md) · [Hosted runner](.github/workflows/step08-domains.yml). Bounded qualification passed: 59 tests, 20 real-source files in all four domains, independently restored and replayed. [Run 50223894863](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50223894863). Legacy CI dependency repairs verified (Steps 03–06 all passed); production storage and public delivery remain unqualified.
