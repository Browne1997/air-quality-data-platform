# ADR 0009: Initial Source and Station Selection

## Status

Accepted initial implementation scope.

Operational settings and model-development policies
remain provisional.

## Date

2026-12-11

## Context

The foundation phase investigated historical and
operational air-quality measurements, station metadata,
historical weather reanalysis, archived weather forecasts
and metadata-driven operational weather acquisition.

The objective is to establish a manageable initial
implementation while preserving an extensible architecture.

## Station selection

Select Olivais as the initial monitoring station.

| Attribute | Value |
|---|---|
| Station name | Olivais |
| EEA station code | PT03071 |
| APA station ID | 3071 |
| Sampling point | PT/SPO-PT03071_06001_100 |
| Latitude | 38.769783 |
| Longitude | -9.107292 |
| Station type | Background |
| Station area | Urban |
| Pollutant | PM2.5 |
| EEA pollutant code | 6001 |

The initial implementation will support one station.

The architecture must remain capable of supporting
multiple stations without redesigning the core pipeline.

Station identifiers and coordinates should be obtained
from configuration and reference data rather than
hardcoded throughout pipeline implementations.

## Selection evidence

Historical 2025 exploration established:

- 8,760 hourly measurement records.
- 8,724 strict-quality eligible measurements.
- 99.589 percent usable coverage.
- 36 excluded measurements.
- Zero missing hourly timestamps.
- Zero duplicate hourly timestamps.
- 8,760 matching historical weather records.

Operational E2a acquisition and revision reconciliation
were demonstrated successfully.

Station geography was reconciled using APA metadata.

Operational weather acquisition was demonstrated using
both the continuous Forecast API and metadata-driven
individual forecast runs.

## Selected source roles

### EEA E1a

Historical validated air-quality measurements and
candidate training targets.

### EEA E2a

Operational air-quality measurements, recent feature
inputs and measurement revision tracking.

### EEA reference metadata

Station and sampling-point attributes.

### APA station geography

Geographic reference information and station coordinates.

### ERA5 historical weather

Retrospective analysis and benchmarking.

Realised future reanalysis weather must not be used
as an operationally available future forecast feature.

### Archived ECMWF Single Runs

Candidate historical weather forecast features.

Training use remains conditional on archive coverage,
historical provenance, availability assumptions and
model-version suitability.

### ECMWF Model Metadata API

Operational model run discovery.

### Recent ECMWF Single Runs

Preferred operational weather forecast acquisition.

### Continuous Forecast API

Alternative operational weather acquisition pathway.

Do not silently substitute this source where individual
run provenance is required.

## Prediction contract

The initial machine-learning task is supervised regression.

Predict hourly PM2.5 concentration in micrograms per
cubic metre at Olivais, 24 hours after forecast issuance.

The prediction target is:

    target_time_utc = issuance_time_utc + 24 hours

The target must not silently shift according to the
latest available measurement timestamp.

Measurement age must be represented explicitly.

The final feature-window length, model algorithm,
freshness thresholds and missing-data policies remain
subject to experimentation and acceptance.

## Initial historical scope

Use the 2025 EEA historical exploration period as the
initial implementation and feasibility reference.

This does not establish that one year of training data
is sufficient for final model performance.

Historical coverage may be expanded after automated
acquisition and quality controls are implemented.

## Proposed orchestration

| Pipeline | Initial proposal |
|---|---|
| EEA E1a | Partitioned historical backfill |
| EEA E2a | Hourly schedule |
| E2a routine reconciliation | Rolling 72-hour lookback |
| E2a extended reconciliation | Daily seven-day lookback |
| Reference metadata | Weekly schedule |
| ERA5 | Partitioned historical backfill |
| Archived ECMWF | Run-partitioned backfill |
| Operational ECMWF | Metadata-driven sensor |
| Weather sensor interval | 15 minutes |
| Weather synchronisation allowance | 10 minutes |
| Weather acquisition horizon | 72 hours |
| Prediction execution | Hourly, readiness gated |

These settings are implementation proposals, not
verified provider guarantees.

## Data architecture

Bronze preserves immutable raw responses and provenance.

Silver normalises timestamps, station identities,
quality information, revisions and forecast-run identity.

Gold constructs point-in-time eligible feature datasets
for model training and operational inference.

Dagster orchestrates the acquisition, transformation,
validation and downstream execution workflows.

MLflow will support experiment tracking, model artifacts
and model lifecycle management.

## Model development strategy

1. Establish a persistence baseline using the latest
   eligible PM2.5 measurement available at issuance.

2. Evaluate models using historical PM2.5, measurement
   age and calendar features.

3. Evaluate the incremental benefit of weather forecast
   features after historical suitability is established.

4. Compare models using chronological evaluation.

5. Track dataset versions, feature definitions,
   parameters, metrics and artifacts using MLflow.

6. Implement operational inference only after input
   readiness and training-serving consistency checks.

## Implementation gates

Before automated source acquisition:

- Verify applicable source licensing and attribution.
- Establish applicable API usage restrictions.

Before final Silver quality policy:

- Verify current official EEA quality flag definitions.
- Establish source-specific measurement eligibility.

Before historical weather backfill:

- Establish archive coverage and request strategy.
- Assess applicable API limits and storage requirements.

Before weather-enhanced model training:

- Assess hindcast and original operational provenance.
- Establish historical availability assumptions.
- Assess model-version compatibility.

Before operational inference:

- Establish measurement freshness thresholds.
- Establish feature completeness requirements.
- Implement retry and recovery policies.
- Validate training-serving consistency.

During first Dagster asset acceptance:

- Verify actual run-history persistence across restart.

## Consequences

The initial implementation scope is deliberately limited
to one station and one pollutant.

The platform will be extensible to additional stations,
pollutants, historical periods and model configurations.

Source-specific limitations remain explicit.

Foundation acceptance establishes readiness to begin
implementation, not production readiness or predictive
performance.

## Supporting evidence

- manifests/eea-exploration.json
- manifests/eea-e2a-exploration.json
- manifests/reference-metadata-exploration.json
- manifests/open-meteo-exploration.json
- docs/decisions/0006-measurement-quality-policy.md
- docs/decisions/0007-incremental-ingestion-and-revisions.md
- docs/decisions/0008-weather-acquisition-strategy.md
