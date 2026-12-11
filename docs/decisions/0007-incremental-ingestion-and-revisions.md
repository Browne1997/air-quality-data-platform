# ADR-0007: Incremental ingestion and observation revisions

## Status

Accepted architectural approach.

Operational configuration remains provisional.

## Date

2026-12-11

## Context

The EEA operational E2a dataset is mutable.

Repeated requests with identical parameters returned
new observations and revisions to existing observations.

Observed revisions included concentration changes,
validity changes and reporting metadata changes.

A conventional append-only or watermark-only ingestion
strategy would not reliably represent these changes.

The project also requires reproducible forecasting
datasets and traceable machine-learning experiments.

## Decision

Adopt rolling-window incremental acquisition with
revision-aware reconciliation.

Preserve immutable raw acquisition snapshots.

Maintain a reconciled current observation state and
traceable historical observation revisions.

Separate acquisition identity from observation identity.

## Acquisition strategy

Use UTC calendar-date request boundaries.

Preserve the complete original response and apply
precise measurement filtering after normalisation.

Proposed initial configuration:

- Hourly E2a acquisition.
- Rolling 72-hour routine lookback.
- Daily seven-day extended reconciliation.
- Separate historical E1a acquisition workflow.

The lookback settings are starting assumptions,
not guarantees that every provider revision is captured.

## Observation identity

Use the following candidate natural key:

- Samplingpoint
- Pollutant
- AggType
- Start
- End

Canonical interval timestamps will be normalised to UTC.

The source dataset category must also be retained.

Cross-category E1a/E2a precedence must be explicitly
defined before combining their canonical states.

## Reconciliation behaviour

For each acquisition:

1. Verify archive integrity and schema compatibility.
2. Validate observation identity.
3. Identify new observation keys.
4. Identify unchanged observations.
5. Identify changed measurement fields.
6. Identify changed reporting metadata.
7. Identify previously known keys absent from the
   current response within comparable coverage.

New observations are inserted.

Unchanged observations must not create unnecessary
measurement revisions.

Measurement changes create traceable revisions.

Reporting-only changes must be distinguishable from
measurement changes.

Absent observations must not automatically trigger
deletion of previously acquired measurements.

## Idempotency

Reprocessing the same acquisition must not create
duplicate canonical observations or duplicate revisions.

Repeated API requests are not expected to return
identical responses.

Archive checksums identify physical response contents.

Observation reconciliation establishes logical identity.

## Temporal provenance

Preserve:

- Original measurement interval timestamps.
- Normalised UTC measurement interval timestamps.
- Original ResultTime.
- Acquisition completion timestamp.
- Acquisition identity.
- Source dataset category.
- Measurement revision history.

Distinguish event time from the time at which our
platform first observed a particular measurement state.

Point-in-time training datasets must not silently use
corrections that were unavailable at the forecast origin.

## Data quality and freshness

Evaluate independently:

- Acquisition success.
- Archive integrity.
- Schema validity.
- Observation-key uniqueness.
- Measurement eligibility.
- Temporal completeness.
- Latest measurement freshness.
- Latest eligible measurement freshness.
- Forecast readiness.

A successful acquisition does not guarantee that a
forecast can be generated.

## Alternatives considered

### Append-only ingestion

Simple but cannot reliably handle revised observations.

### Full dataset replacement

Can represent current state but requires additional
history retention and repeated processing.

### Watermark-only ingestion

Efficient for new observations but misses changes
behind the acquisition watermark.

### Provider change feed

Potentially useful, but a suitable EEA interface
has not been established.

### Rolling-window reconciliation

Supports recent additions and revisions while
preserving acquisition evidence.

Selected for initial implementation.

## Consequences

Positive:

- Traceable source acquisitions.
- Revision-aware observation handling.
- Improved reproducibility.
- Explicit temporal data-quality checks.
- Support for point-in-time dataset construction.

Negative:

- Additional reconciliation complexity.
- Additional storage requirements.
- Repeated retrieval of overlapping observations.
- Need for explicit revision and retention policies.

## Deferred decisions

- Physical storage implementation for revision history.
- E1a/E2a precedence and promotion.
- Final operational quality policy.
- Acceptable freshness thresholds.
- Raw acquisition retention period.
- Atomic writes and concurrent reconciliation controls.
- Handling of out-of-order acquisition processing.
- Recovery and retry policies.
- Long-term historical reconciliation frequency.

## Acceptance evidence

See:

- manifests/eea-e2a-exploration.json
- docs/data-sources/eea-air-quality.md

The architectural decision is supported by exploratory
evidence. Production implementation and operational
acceptance remain outstanding.
