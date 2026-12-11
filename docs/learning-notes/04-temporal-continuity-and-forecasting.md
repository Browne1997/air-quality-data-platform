# Temporal Continuity and Forecasting Feasibility

Date: 2026-12-08

## Learning objectives

- Time-series continuity
- Explicit hourly calendars and time spines
- SQL window functions
- LAG and LEAD
- Gaps and islands
- Rolling historical windows
- Forecast target alignment
- Training sample eligibility
- Database result lifecycle management
- Data leakage prevention

## Forecasting objective

Predict PM2.5 concentration 24 hours ahead.

The provisional forecasting station is Olivais,
Lisbon, Portugal.

Station code: PT03071

Sampling point: PT/SPO-PT03071_06001_100

## Temporal profiling procedure

```bash
uv run --locked python \
  scripts/exploration/profile_temporal_continuity.py
```

The script constructs an explicit hourly calendar
for 2025 and reconciles source observations against it.

Duplicate timestamps and unexpected measurement
intervals are checked before continuity analysis.

## Quality selection

The exploratory selection requires:

- Validity = 1
- Verification = 1
- A non-null finite concentration
- A matching hourly timestamp

Official quality flag semantics remain outstanding.

## Historical coverage

- Expected hours: 8,760
- Missing timestamps: 0
- Provisionally usable hours: 8,724
- Quality-excluded hours: 36
- Annual usable coverage: 99.589 percent
- Duplicate timestamp validation: PASS
- Hourly interval validation: PASS

All 36 excluded observations had validity -1,
verification 1 and zero concentration.

No provisionally usable Olivais observations had
zero concentration.

This station-specific finding does not justify
excluding all zero concentrations across the corpus.

## Consecutive excluded periods

| Start | End (exclusive) | Hours |
|---|---|---:|
| 2025-01-19 17:00 | 2025-01-19 20:00 | 3 |
| 2025-03-16 19:00 | 2025-03-17 00:00 | 5 |
| 2025-04-28 10:00 | 2025-04-29 02:00 | 16 |
| 2025-09-10 09:00 | 2025-09-10 13:00 | 4 |
| 2025-12-12 23:00 | 2025-12-13 05:00 | 6 |
| 2025-12-13 11:00 | 2025-12-13 13:00 | 2 |

Timestamps retain the original source convention.

- Number of excluded periods: 6
- Total excluded duration: 36 hours
- Longest excluded period: 16 hours
- Mean excluded duration: 6 hours
- Number of usable sequences: 7
- Longest usable sequence: 3,223 hours
- Shortest usable sequence: 6 hours

The excluded periods are not independently confirmed
equipment outages.

## Monthly coverage

Seven months achieved 100 percent provisional coverage.

April had the lowest monthly coverage at 97.78 percent.

## Training sample eligibility

Forecast horizon: 24 hours.

Historical windows include the current observation.

The strict exploratory policy requires every observation
in the historical window and the future target to satisfy
the provisional quality selection.

| History | Potential | Eligible | Excluded | Eligibility |
|---|---:|---:|---:|---:|
| 1h | 8736 | 8664 | 72 | 99.18% |
| 24h | 8713 | 8520 | 193 | 97.78% |
| 72h | 8665 | 8232 | 433 | 95.00% |
| 168h | 8569 | 7656 | 913 | 89.35% |

The maximum potential sample count is:

N - W + 1 - H

Where N is the number of hourly timestamps,
W is the historical window length and
H is the forecast horizon.

## Key findings

Annual measurement coverage is not equivalent to
machine learning training eligibility.

A single excluded observation can affect multiple
rolling feature windows.

Longer historical windows provide additional context
but increase sensitivity to quality gaps.

The final historical window should be selected through
controlled model experimentation.

No imputation policy has been selected.

## Time spine

An explicit hourly calendar preserves missing timestamps.

Without a complete time spine, a one-row SQL lag does
not necessarily represent a one-hour temporal lag.

## Gaps and islands

Consecutive sequences were identified by detecting
changes in quality classification using LAG and
assigning group identifiers using a cumulative SUM.

This technique can be reused for sensor availability,
equipment monitoring and operational data quality.

## DuckDB troubleshooting

The initial profiling execution failed with:

ResourceInUseException: connection has an unfinished
result from execute().

The failure occurred when switching from execute()
validation queries to the shared relation-based
profiling function.

Three scalar validation queries used:

```python
.fetchone()[0]
```

These were changed to:

```python
.fetchall()[0][0]
```

The subsequent execution completed successfully.

This supports incomplete result consumption as the
cause of the observed connection error.

The correction was limited to the temporal profiling
script. No dependency or shared helper changes were
required.

Fetching all results is appropriate for these scalar
queries, but may be inappropriate for large result sets.

## Architectural implications

Bronze:
- Preserve source observations and quality flags.

Silver:
- Validate temporal intervals and uniqueness.
- Standardise timestamps.
- Interpret quality flags.
- Identify missing and quality-excluded observations.

Gold:
- Construct historical features and future targets.
- Apply explicit training eligibility rules.
- Prevent temporal leakage.

MLflow:
- Track historical window configuration.
- Track training dataset versions.
- Record sample eligibility and model performance.
- Compare experiments on consistent evaluation periods.

## Limitations

- Quality flag interpretation remains provisional.
- Source timestamps have not yet been converted to UTC.
- Historical publication latency is not accounted for.
- Weather feature availability is not assessed.
- Chronological train, validation and test splits
  have not yet been implemented.
- Measurement availability at forecast issuance time
  has not been established.
- No final feature configuration has been selected.
- No model has been trained.

## Acceptance

Temporal continuity profiling completed successfully.

Olivais remains the leading provisional candidate
for the 24-hour PM2.5 forecasting objective.
