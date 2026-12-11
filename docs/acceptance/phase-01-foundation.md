# Phase 01: Project Foundation Acceptance

## Status

Accepted and closed.

Technical foundation acceptance, Git baseline publication
and development workflow establishment have passed.

## Date

2026-12-11

## Objective

Establish a reproducible data engineering platform
for air-quality monitoring and machine learning.

The initial predictive objective is to estimate hourly
PM2.5 concentration at Olivais, Lisbon, 24 hours after
forecast issuance.

## Foundation milestones

| Milestone | Status |
|---|---|
| 1A - Project scope and source discovery | Accepted |
| 1B - Environment and project scaffolding | Accepted |
| 1C - Initial documentation and ADRs | Accepted |
| 1D - Exploratory data acquisition | Accepted |
| 1E - Dependencies and VS Code configuration | Accepted |
| 1F - Dagster runtime and persistent storage | Accepted |
| 1G - Dataset provenance | Accepted |
| 1H - DuckDB and Parquet exploration | Accepted |
| 1I - Data-source and station feasibility | Accepted |
| 1J - Foundation acceptance and Git workflow | Accepted |

## Development environment

| Component | Verified version |
|---|---|
| Python | 3.12.16 |
| uv | 0.13.13 |
| Dagster | 1.13.32 |
| DuckDB | 2.0.1 |
| PyYAML | 6.0.4 |

The development environment uses WSL Ubuntu and VS Code.

Python dependencies are isolated in a project virtual
environment and resolved through uv.lock.

The dependency lock check resolved 106 packages.

## Dagster infrastructure

The following capabilities were demonstrated:

- Successful project definition loading.
- Successful local webserver startup.
- Daemon health inspection.
- Persistent local instance storage.
- Generated SQLite runtime databases.
- Reusable startup script.
- Version-controlled instance configuration.

Persistent storage was configured and database files
were observed.

Actual run-history persistence across restart remains
to be tested after the first asset materialisation.

No production assets, schedules or sensors have yet
been implemented.

## Historical air-quality feasibility

The EEA E1a exploration established:

- 228,492 observation records.
- 30 sampling points.
- Hourly and daily aggregation types.
- Successful Parquet inspection using DuckDB.
- No duplicate natural observation keys in the
  examined historical dataset.

Olivais historical 2025 coverage:

- 8,760 hourly records.
- 8,724 strict-quality eligible measurements.
- 36 excluded measurements.
- 99.589 percent usable coverage.
- No missing hourly timestamps.
- Longest usable sequence of 3,223 hours.

Quality eligibility remains an exploration policy,
not the final production quality contract.

## Operational air-quality feasibility

EEA E2a API acquisition was demonstrated successfully.

Exploration established:

- Compatible sampled historical and operational schemas.
- Evidence of calendar-day request boundary behaviour.
- Overlapping acquisition snapshots.
- New observation discovery.
- Measurement revisions.
- Reporting metadata revisions.
- Station-specific freshness diagnostics.
- Fixed UTC+01:00 hourly source timestamp conventions.

The corrected freshness experiment established a complete
24-hour eligible feature window at Olivais.

This does not establish a guaranteed freshness SLA.

Routine and extended revision lookbacks remain provisional.

## Reference data feasibility

EEA station metadata and APA geographic reference data
were acquired and reconciled.

Olivais was selected as the initial implementation station.

| Attribute | Value |
|---|---|
| EEA station ID | PT03071 |
| APA station ID | 3071 |
| Sampling point | PT/SPO-PT03071_06001_100 |
| Latitude | 38.769783 |
| Longitude | -9.107292 |
| Pollutant | PM2.5 |

The architecture is intended to support additional
stations through configuration and reference data.

Historical applicability of current reference metadata
has not been independently established.

## Weather feasibility

Six independent Open-Meteo API acquisitions were
successfully completed.

The exploration demonstrated:

- ERA5 historical weather acquisition.
- 8,808 historical hourly weather records.
- Complete alignment with 8,760 Olivais observations.
- Archived individual ECMWF forecast acquisition.
- Forecast overlap and composite identity.
- Simulated point-in-time forecast selection.
- Continuous operational forecast acquisition.
- Machine-readable model metadata acquisition.
- Metadata-driven recent Single Runs acquisition.
- Complete 24-hour future weather coverage in the
  tested operational examples.

The six independent response payloads totalled
505,804 bytes.

Metadata-driven request lineage was verified.

Independent response run identity, first availability
and historical point-in-time availability remain
unverified.

## Selected architecture

Dagster provides orchestration and observability.

Parquet provides the initial analytical storage format.

DuckDB provides the initial analytical processing engine.

The proposed data layers are:

- Bronze: immutable raw data and provenance.
- Silver: normalised and quality-aware records.
- Gold: point-in-time training and inference features.

MLflow is planned for experiment tracking and model
lifecycle management.

Docker and production deployment are deferred.

## Prediction contract

The selected initial task is supervised regression.

The prediction target is hourly PM2.5 concentration
24 hours after forecast issuance.

The target must not silently shift according to
the latest available measurement timestamp.

The initial historical reference period is 2025.

The model algorithm, historical feature window and
maximum acceptable measurement age remain unresolved.

## Repository readiness audit

The pre-documentation audit established:

- Correct repository identity and GitHub remote.
- Current branch main.
- No local commits.
- No remote branch references returned.
- 55 files eligible for version control.
- No eligible files exceeding 1 MiB.
- 12 required Git exclusions passed.
- 13 required version-controlled file checks passed.
- 21 Python files passed syntax validation.
- Startup script syntax and executable checks passed.
- Dependency lock verification passed.
- Dagster definitions validation passed.

The audit did not execute every exploration script
or perform a comprehensive credential scan.

The repository inventory will change when final
acceptance documentation is added.

## Evidence references

- manifests/eea-exploration.json
- manifests/eea-e2a-exploration.json
- manifests/reference-metadata-exploration.json
- manifests/open-meteo-exploration.json
- config/project.yaml
- config/dagster.yaml
- docs/data-sources/
- docs/decisions/
- docs/learning-notes/
- docs/roadmap.md

## Deferred requirements

Implementation-stage requirements and acceptance
gates are maintained in docs/roadmap.md.

## Acceptance boundaries

Foundation acceptance establishes readiness to begin
controlled pipeline implementation.

It does not establish:

- Source licensing compliance.
- Automated ingestion reliability.
- Final production quality policies.
- Historical point-in-time correctness.
- Model predictive performance.
- Training-serving consistency.
- Operational prediction readiness.
- Production deployment readiness.

## Final closure evidence

Closure date: 2026-12-11

Technical foundation baseline commit:

    888846c1c8ea446ae455383b7769ccc11f369bac

The initial baseline contained 57 committed files.

Verified outcomes:

- Initial Git commit created successfully.
- GitHub main branch published successfully.
- Local and remote main commit identities matched.
- Development branch created and published.
- Local and remote dev commit identities matched.
- Main and dev shared the technical foundation baseline.
- Working tree was clean.

The staged credential pattern scan reported no candidates.
This was a lightweight scan, not a comprehensive security
assessment.

All ten foundation milestones are accepted.

The deferred implementation gates remain open.

Phase 2 may begin.
