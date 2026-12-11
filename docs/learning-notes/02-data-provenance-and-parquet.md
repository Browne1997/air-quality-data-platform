# Learning Notes 02: Data Provenance and Parquet

## Date

2026-12-07

## Learning objectives

- Understand dataset provenance and lineage.
- Establish source file integrity.
- Create machine-readable dataset manifests.
- Understand columnar storage.
- Query Parquet files directly using DuckDB.
- Discover source schemas before pipeline design.
- Understand the importance of data profiling.

## Data provenance

Provenance records the origin and acquisition history
of a dataset.

Lineage describes how data flows through processing
and transformation stages.

Integrity establishes whether physical data matches
its expected identity.

These concepts support reproducibility and auditing.

## Dataset manifest

The exploratory dataset manifest is located at:

manifests/eea-exploration.json

It records acquisition parameters, archive identity,
integrity checks and outstanding validation tasks.

Requested coverage is distinguished from observed
coverage.

## Exploratory dataset

Provider: European Environment Agency

Country: Portugal

Requested pollutant: PM2.5

Reporting category: E1a

Requested period: 2025-01-01 to 2026-01-01

Acquisition method: Manual download

Archive size: 467528 bytes

Parquet files: 30

SHA-256:
2e607c8614e906e39df7b56b2c2151187f0e98c63deb7ce4b60fbe6a371e351a

## Integrity verification

The following checks passed:

- Archive existence
- Archive size
- SHA-256 comparison
- ZIP integrity
- Parquet file count
- Git exclusion

The original archive remained unchanged following
extraction.

## Parquet

Parquet is a typed column-oriented data format.

Benefits include compression, column pruning,
predicate pushdown and embedded schema metadata.

Analytical engines can query selected columns
without importing the entire dataset into a
persistent database.

## DuckDB

DuckDB is an embedded analytical SQL engine.

The initial installed version is 2.0.1.

Exploration uses in-memory connections.

DuckDB can query one or multiple Parquet files
directly.

## Initial exploration results

Total source records: 228492

Source files: 30

Extracted disk usage: approximately 2.8 MiB

Record count distribution:

| Records per file | Number of files |
|---|---|
| 8760 | 26 |
| 365 | 2 |
| 1 | 2 |

A non-leap year contains 8760 hours.

Record counts alone do not prove complete or valid
hourly coverage.

Files containing 365 records may represent daily
aggregation rather than missing hourly data.

This requires further profiling.

## Observed schema

The inspected Parquet file contains 12 columns:

- Samplingpoint
- Pollutant
- Start
- End
- Value
- Unit
- AggType
- Validity
- Verification
- ResultTime
- DataCapture
- FkObservationLog

The inspected sample contains pollutant code 6001
and one-hour measurement intervals.

Formal field and flag definitions require
verification against EEA documentation.

## Temporal semantics

Measurement time, result time and ingestion time
are distinct concepts.

Sample ResultTime values occur substantially later
than the corresponding measurement intervals.

The precise meaning of ResultTime requires source
documentation.

This distinction is important for operational
forecasting and avoiding temporal data leakage.

## Reusable exploration

The profiling script is located at:

scripts/exploration/profile_eea.py

It uses portable paths, reusable functions, input
validation and an in-memory DuckDB view.

The script is separate from production Dagster
definitions.

## Future automation

Manual exploration will inform the design of:

- Source acquisition assets
- Provenance generation
- Source integrity checks
- Raw data materialization
- Data quality checks
- Analytical transformations
- Forecasting feature generation

## Outstanding questions

- Actual dataset-wide temporal coverage
- Measurement units
- Aggregation types
- Validity and verification flag definitions
- Missing and duplicate observations
- Sampling point geographic metadata
- Lisbon monitoring station suitability
- Source licensing
- Recurring ingestion availability
- Measurement reporting latency

Comprehensive profiling results will be added
following execution and review of the profiling script.

## Comprehensive profiling results

The reusable EEA profiling script executed
successfully across all 30 source Parquet files.

### Observed dataset coverage

- Total records: 228492
- Distinct sampling points: 30
- Pollutant code: 6001
- Measurement unit: ug.m-3
- Earliest measurement start: 2025-01-01 00:00:00
- Latest measurement end: 2026-01-01 00:00:00
- Timestamp timezone: not yet verified

### Measurement frequencies

- Hourly records: 227762
- Hourly sampling points: 28
- Daily records: 730
- Daily sampling points: 2

Twenty-six sampling points contain 8760 hourly
records each.

Two sampling points contain 365 daily records each.

Two hourly sampling points contain only one record
each.

### Structural data quality

- Duplicate candidate observation keys: 0
- Null concentration values: 0
- Negative concentration values: 0
- Zero concentration values: 52576
- Null DataCapture values: 228492

### Semantic data quality

Validity flag distribution:

| Validity | Records |
|---|---:|
| 1 | 179910 |
| -1 | 37958 |
| 2 | 10624 |

All records have Verification equal to 1.

Official flag definitions remain to be verified.

Some zero concentration values occur alongside
validity flag -1.

Consequently, null checks alone cannot establish
whether measurements are usable.

Zero concentration values must not be universally
discarded without considering source quality flags.

### Unfiltered concentration statistics

- Mean: 4.09 ug.m-3
- Median: 3.00 ug.m-3
- Maximum: 191.70 ug.m-3

These statistics include mixed validity categories
and measurement frequencies.

They should not be interpreted as quality-filtered
air pollution statistics.

### Result time diagnostics

The median difference between measurement end
and ResultTime was 438.08 days.

This is not independently verified publication
latency.

The formal meaning of ResultTime remains to be
established.

### Architectural implications

Bronze should preserve source measurements and
quality metadata without destructive filtering.

Silver should standardise source fields, interpret
quality flags and represent missing observations.

Gold should select measurements appropriate to
the forecasting objective.

Historical verified data and operationally available
data require separate feasibility assessments.

### Additional quality profiling

A separate reusable script investigates:

scripts/exploration/profile_eea_quality.py

It compares validity categories, hourly timestamp
coverage and provisional quality-filtered statistics.

The script uses a generated hourly time grid and
a LEFT JOIN to distinguish absent timestamps from
existing observations.

Quality flag interpretations remain provisional
until verified against source documentation.

## Semantic data quality and measurement eligibility

Date: 2026-12-08

Initial profiling conservatively selected validity
flag 1 because other flag meanings had not been
established.

Official reporting guidance subsequently identified
flag 2 as a valid measurement affected by the
instrument detection limit.

The revised hourly policy increased eligible
observations from 179,702 to 190,325.

The number of sampling points meeting the
exploratory 90 percent annual coverage threshold
increased from 13 to 15.

No additional measurements were acquired.

This demonstrates the difference between:

- Structural data quality.
- Semantic data quality.
- Provider validity.
- Verification status.
- Model-specific eligibility.

A structurally complete dataset can still be
misinterpreted if source semantics are unknown.

Provider-valid measurements are not automatically
appropriate for every machine learning objective.

Detection-limit measurements introduce additional
statistical considerations, including censoring.

Source flags should be preserved so that alternative
modelling policies remain reproducible.

Future MLflow experiments should record the quality
policy used to construct each training dataset.

The revised interpretation did not change the
Olivais temporal continuity findings.

See ADR 0006 and the quality policy assessment
section of the measurement provenance manifest.
