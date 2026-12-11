# ADR 0008: Weather Acquisition Strategy

## Status

Accepted architectural direction.

Operational configuration remains provisional.

## Date

2026-12-11

## Context

The platform aims to predict PM2.5 concentration at a
monitoring station 24 hours after forecast issuance.

Meteorological inputs must be selected according to
their availability at issuance rather than simply
matching future observation timestamps.

Exploration demonstrated successful acquisition of
ERA5 reanalysis, archived ECMWF forecast runs,
continuous operational forecasts, model metadata
and a metadata-selected recent forecast run.

## Decision

Use metadata-driven acquisition of individual ECMWF
forecast runs as the preferred operational architecture.

Use partitioned historical acquisition for candidate
archived forecast features.

Retain ERA5 for retrospective analysis and benchmarking.

Retain the continuous Forecast API as an alternative
pathway with explicitly weaker run-level provenance.

Do not silently substitute realised future reanalysis
weather for unavailable forecast features.

## Proposed Dagster orchestration

A sensor will periodically evaluate upstream model metadata.

When a new eligible model run is discovered, the sensor
will request execution of a separate acquisition job.

The acquisition job will retrieve the specified run,
validate the response and persist immutable raw evidence.

Successful materialisation, rather than sensor discovery
alone, must establish successful ingestion.

Historical acquisition will use partitions and backfills.

## Provisional configuration

| Setting | Initial proposal |
|---|---|
| Weather model | ecmwf_ifs |
| Metadata polling | Every 15 minutes |
| Synchronisation allowance | 10 minutes |
| Requested forecast coverage | 72 hours |
| PM2.5 prediction horizon | 24 hours |
| Storage | Immutable raw snapshots |

These values are implementation candidates, not verified
provider guarantees or final production settings.

## Data identity

The proposed logical forecast identity comprises:

- Station or requested location identity.
- Weather model identity.
- Requested model initialisation timestamp.
- Forecast valid timestamp.

Acquisition snapshot or version identity must additionally
be retained where responses can be revised.

Forecasts from different initialisations must not be
deduplicated solely by valid timestamp.

## Temporal selection

Historical and operational features should use a shared
point-in-time selection contract.

A selected forecast must cover the required valid time
and satisfy the applicable availability constraint.

Reported, observed and assumed availability must be
represented separately.

Historical assumptions must be explicit and must not be
presented as verified first availability.

Operational inputs must have been acquired successfully
before they are used for prediction.

## Data layers

Bronze:

- Preserve raw response bytes.
- Preserve request parameters and acquisition timestamps.
- Preserve source metadata and checksums.

Silver:

- Normalise weather records to a shared schema.
- Preserve model identity and forecast lead time.
- Preserve requested and returned coordinates.
- Preserve availability provenance and snapshot identity.

Gold:

- Select eligible inputs as of forecast issuance.
- Apply consistent feature transformations.
- Construct training and inference datasets.
- Enforce input readiness requirements.

## Alternatives considered

### Reanalysis-only acquisition

Rejected as the sole operational feature source because
future realised weather would not be available at issuance.

### Continuous Forecast API

Retained as an alternative, but not preferred where
individual run provenance is required.

### Fixed-time Single Runs acquisition

Possible, but a fixed publication delay cannot guarantee
that the requested run is available.

### Metadata-driven Single Runs acquisition

Preferred because the exploration demonstrated a
successful request selected from persisted model metadata.

## Consequences

Benefits:

- Explicit acquisition lineage.
- Reduced unnecessary forecast downloads.
- Improved forecast-run reproducibility.
- Better separation of valid time and availability time.
- Shared historical and operational schema design.

Costs:

- Additional metadata polling and state management.
- Retry and recovery logic.
- Handling of revised and missed model runs.
- More complex temporal feature selection.

## Deferred implementation decisions

- Sensor cursor and run-key design.
- Atomic persistence and materialisation.
- Retry and backoff policies.
- Missed-run recovery.
- Revised-run handling.
- Provider rate limits and licensing.
- Historical availability policy.
- Forecast model-version compatibility.
- Retention and storage lifecycle.
- Final training and inference readiness rules.

## Evidence and limitations

See:

- manifests/open-meteo-exploration.json
- docs/data-sources/open-meteo-weather.md

One recent metadata-driven acquisition succeeded.

This does not establish universal run availability,
independently verified response identity, historical
point-in-time correctness or production readiness.
