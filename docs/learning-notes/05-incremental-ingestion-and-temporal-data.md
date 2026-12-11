# Learning notes 05: Incremental ingestion and temporal data

## 1. Full versus incremental ingestion

Full ingestion retrieves the entire selected dataset.

Incremental ingestion retrieves a subset of data
based on time, identity or change information.

Incremental ingestion does not necessarily mean
retrieving only previously unseen records.

Mutable sources require revision-aware strategies.

## 2. Watermarks

A watermark represents a processing or acquisition
boundary.

For example, the latest successfully processed
measurement timestamp.

Watermark-only ingestion may miss late-arriving
observations and corrections to earlier records.

## 3. Rolling lookback windows

A rolling lookback intentionally retrieves overlapping
historical periods.

Previously acquired observations are reconciled
against the new response.

This trades additional retrieval and processing
for improved detection of late arrivals and revisions.

A lookback window cannot guarantee detection of
revisions older than the window.

## 4. Idempotency

Idempotency means that safely repeating a processing
operation does not introduce unintended state changes.

Processing the same acquisition twice should not
create duplicate observations or duplicate revisions.

It does not mean that an external API must return
identical responses for identical requests.

## 5. Physical and logical identity

A SHA-256 checksum fingerprints file contents.

Two archives may have different checksums while
containing logically identical observations.

The initial E2a archive and Boundary Test A
demonstrated this behaviour.

Physical integrity and logical deduplication
are separate concerns.

## 6. Natural keys and reconciliation

A natural key identifies a logical observation
using meaningful source attributes.

For the investigated EEA data:

Samplingpoint + Pollutant + AggType + Start + End

Reconciliation compares observation keys and fields
across acquisitions.

Possible outcomes include:

- New observation.
- Unchanged observation.
- Measurement revision.
- Reporting metadata revision.
- Previously known observation absent from response.

Absence is not automatically equivalent to deletion.

## 7. Event time and acquisition time

Event time describes when a measurement occurred.

Reporting time describes provider reporting activity.

Acquisition time describes when our platform
received the source response.

These timestamps answer different questions.

The time at which our platform first observes a
revision is not necessarily the time at which the
provider first published it.

## 8. Bitemporal data concepts

Temporal data can have two independent dimensions:

- When a fact applies in the real world.
- When a particular version of that fact became
  known to the system.

Observation revision history supports this distinction.

The project has not yet implemented a formal
bitemporal storage model.

## 9. Timezone normalisation

API request timezones and returned measurement
timezones may follow different conventions.

The EEA investigation demonstrated the importance
of separating these concepts.

Hourly EEA measurement intervals use fixed UTC+1.

The analytical representation will use UTC.

Original source timestamps remain available
for provenance and troubleshooting.

## 10. Temporal spines

A temporal spine explicitly represents every expected
time interval.

Joining observations against this spine makes missing
or ambiguous intervals visible.

Counting records alone is not always sufficient
to establish temporal completeness.

## 11. Freshness versus completeness

Freshness measures how recent data is.

Completeness measures whether expected observations
are available.

Eligibility measures whether observations satisfy
a defined quality policy.

A dataset can be complete but stale.

A dataset can be recent but contain invalid
measurements.

Forecast readiness depends on the combined
requirements of the downstream model.

## 12. Point-in-time correctness

A forecasting dataset should use only information
that would have been available at its forecast origin.

Using retrospectively corrected measurements can
produce overly optimistic historical evaluation.

Acquisition timestamps and revision history help
establish which observation versions were known.

Historical E1a data alone does not reconstruct
the original operational availability of every record.

## 13. Forecast horizon and delayed inputs

A model predicting 24 hours beyond its latest
measurement does not necessarily predict 24 hours
beyond the time the forecast is issued.

If the latest eligible observation is four hours old,
a fixed 24-hour model provides approximately 20 hours
of remaining forecast lead.

The training and serving definitions must agree.

## 14. Dagster application

Future Dagster assets will orchestrate:

- Raw acquisition.
- Integrity and schema validation.
- Timestamp normalisation.
- Observation reconciliation.
- Revision tracking.
- Quality and freshness checks.
- Feature dataset construction.
- Model training and evaluation.

Dagster coordinates these operations.

The data-processing code remains responsible for
implementing correct reconciliation, temporal joins
and persistence semantics.

## 15. Practical lessons from EEA

The investigation demonstrated:

- Successful repeated API acquisition.
- Calendar-date request filtering behaviour.
- Physical versus logical data identity.
- Late-arriving observations.
- Measurement and quality-flag revisions.
- Reporting-only revisions.
- Different measurement and eligible freshness.
- Explicit temporal feature-window validation.

These findings informed ADR-0007.

The same engineering concepts apply to other
mutable environmental and operational data sources.
