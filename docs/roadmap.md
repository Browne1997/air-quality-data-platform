# Air Quality Data Platform Roadmap

## Objective

Develop practical data engineering and machine-learning
engineering skills through an end-to-end air-quality
prediction platform.

The initial objective is hourly PM2.5 prediction at
Olivais, 24 hours after forecast issuance.

## Implementation principles

- Build incrementally.
- Document architectural decisions.
- Validate each implementation milestone.
- Preserve source provenance.
- Separate raw data from version-controlled code.
- Prefer reproducible and idempotent workflows.
- Preserve temporal correctness.
- Avoid premature infrastructure complexity.
- Distinguish feasibility from production readiness.

## Phase 1: Project foundation

Status: Complete and accepted on 2026-12-11.

Scope:

- Reproducible development environment.
- Dagster infrastructure.
- Source feasibility.
- Data profiling.
- Provenance.
- Initial architecture.
- Git baseline.

Acceptance reference:

    docs/acceptance/phase-01-foundation.md

## Phase 2: Dagster assets and automated ingestion

Status: Next implementation phase.

Proposed sequence:

1. Validate applicable source licensing and API limits.
2. Establish the initial automated EEA acquisition route.
3. Introduce project configuration loading and validation.
4. Implement the first Dagster software-defined asset.
5. Establish immutable raw response persistence.
6. Record acquisition metadata and checksums.
7. Materialise the first asset.
8. Verify run-history persistence across restart.
9. Introduce historical acquisition partitions.
10. Implement incremental operational acquisition.
11. Introduce tests and failure recovery.

Acceptance must establish reproducible ingestion,
successful materialisation and traceable raw evidence.

## Phase 3: Bronze, Silver and Gold data layers

Status: Pending.

Scope:

- Bronze raw storage contracts.
- Silver normalised observation schemas.
- UTC timestamp normalisation.
- Station and pollutant identity.
- Measurement quality policies.
- Revision-aware processing.
- Analytical Parquet datasets.
- DuckDB transformations.
- Initial Gold dataset contracts.

## Phase 4: Weather pipeline integration

Status: Pending.

Scope:

- Historical ERA5 ingestion.
- Archived forecast acquisition.
- Model metadata discovery.
- Operational Single Runs acquisition.
- Shared forecast schemas.
- Model run and snapshot identity.
- Historical availability provenance.
- Weather and air-quality temporal alignment.

## Phase 5: Data quality and orchestration automation

Status: Pending.

Scope:

- Dagster asset checks.
- Schema validation.
- Completeness and uniqueness.
- Freshness.
- Scheduled ingestion.
- Metadata-driven sensors.
- Retry and recovery.
- Revision reconciliation.
- Backfills.
- Observability and alerting.

## Phase 6: Feature engineering and training datasets

Status: Pending.

Scope:

- Point-in-time feature selection.
- Historical PM2.5 lag features.
- Rolling statistics.
- Calendar features.
- Measurement age.
- Candidate weather forecast features.
- Chronological dataset splits.
- Leakage prevention.
- Dataset and feature versioning.

## Phase 7: Machine learning and MLflow

Status: Pending.

Scope:

- Persistence baseline.
- PM2.5-only regression models.
- Conditional weather-enhanced models.
- Chronological evaluation.
- Experiment tracking.
- Model artifacts.
- Model selection and registration.

## Phase 8: Operational forecasting and monitoring

Status: Pending.

Scope:

- Readiness-gated inference.
- Scheduled predictions.
- Prediction provenance.
- Delayed ground-truth reconciliation.
- Model performance monitoring.
- Data drift.
- Model retraining policies.

## Phase 9: Containerisation, CI/CD and deployment

Status: Pending.

Scope:

- Docker.
- Reproducible service deployment.
- CI/CD.
- Persistent service configuration.
- Production orchestration storage.
- MLflow deployment.
- Security and access management.
- Backup and recovery.
- Operational documentation.

## Outstanding implementation gates

| ID | Requirement | Required before |
|---|---|---|
| G01 | Source licensing and attribution | Applicable automated acquisition or redistribution |
| G02 | API usage limits | Recurring acquisition and bulk backfills |
| G03 | Automated historical EEA acquisition route | Historical ingestion implementation |
| G04 | Current official EEA quality flag definitions | Final Silver quality policy |
| G05 | Source-specific measurement eligibility | Production feature selection |
| G06 | Historical ECMWF forecast coverage | Full historical forecast backfill |
| G07 | Hindcast and original operational provenance | Weather-enhanced model training |
| G08 | Historical point-in-time availability policy | Operational-style model evaluation |
| G09 | Model-version compatibility | Weather-enhanced model acceptance |
| G10 | Measurement freshness thresholds | Operational inference |
| G11 | Feature completeness requirements | Operational inference |
| G12 | Sensor retries and missed-run recovery | Unattended weather acquisition |
| G13 | Actual Dagster run-history persistence | First asset acceptance |
| G14 | Training-serving consistency | Operational model deployment |
| G15 | Revision precedence and retention policy | Production revision reconciliation |
| G16 | Historical applicability of station metadata | Historical geographic claims |
| G17 | ResultTime timezone and interpretation | Any latency calculation using ResultTime |
| G18 | Historical dataset sufficiency | Final model acceptance |

All gates are initially open.

A gate may be closed only when its required evidence
has been documented and accepted.

## Provisional operational settings

Initial settings are maintained in config/project.yaml.

These settings include acquisition intervals, revision
lookbacks, weather sensor polling and forecast coverage.

They must not be interpreted as provider guarantees.

## Scope management

The first implementation supports one station and one
pollutant.

Additional stations, pollutants, data sources and
infrastructure should be introduced incrementally.

Unresolved weather training suitability does not prevent
implementation of a PM2.5-only baseline pipeline.

However, realistic operational evaluation still requires
an appropriate historical measurement availability policy.
