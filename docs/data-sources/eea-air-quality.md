# Data Source: European Environment Agency

## Purpose

The European Environment Agency (EEA) provides historical
air quality measurements for the Air Quality Data Platform.

The initial machine learning objective is to predict
PM2.5 concentration at a monitoring station 24 hours ahead.

## Source selection

The EEA was selected as the initial historical air quality
data source because it provides real-world monitoring data
and supports exploration of European monitoring stations.

The project initially focuses on Portugal, with Lisbon
as the preferred geographic area.

Lisbon station suitability remains subject to verification.

## Exploratory acquisition

Date acquired: 2026-12-07

Acquisition method: Manual download

Download parameters:

| Parameter | Value |
|---|---|
| Country | Portugal |
| Pollutant | PM2.5 |
| Data category | E1a |
| Requested start date | 2025-01-01 |
| Requested end date | 2026-01-01 |
| Data format | Parquet |
| Archive format | ZIP |

E1a represents verified air quality reporting data.

The exact download URL and licensing conditions remain
to be documented.

## Local storage

Original archive:

data/exploration/eea/ParquetFiles.zip

Archive size: 467528 bytes

Contained Parquet files: 30

Internal directory: E1a/

The original archive is retained without modification.

The data directory is excluded from Git.

## Dataset provenance

The machine-readable provenance manifest is maintained at:

manifests/eea-exploration.json

The manifest records:

- Dataset identity
- Acquisition parameters
- File size
- SHA-256 checksum
- Archive inventory
- Verification status
- Observed coverage
- Licensing status

## Archive verification

The following checks were completed:

- File existence
- File format identification
- Exact file size
- SHA-256 checksum comparison
- ZIP integrity testing
- Archive inventory
- Git exclusion

The archive passed these checks.

Archive integrity does not establish measurement quality.

## Initial observations

The archive contains Parquet files of substantially
different sizes.

Possible explanations include differences in observation
counts, missing measurements and reporting frequency.

These explanations have not yet been verified.

## Outstanding data profiling

The following properties must be established:

- Parquet schema
- Observation counts
- Pollutant identity within the data
- Measurement units
- Monitoring station identifiers
- Station names and coordinates
- Actual temporal coverage
- Measurement frequency
- Missing observations
- Duplicate observations
- Validity and verification flags

## Historical versus recurring ingestion

The initial manual download is intended for exploration
and source feasibility assessment.

The long-term platform will investigate automated
acquisition of historical and regularly updated data.

Historical ingestion and recurring ingestion may use
different source interfaces and reporting categories.

The availability and latency of current measurements
must be assessed separately from historical coverage.

## Licensing

Licensing and attribution requirements have not yet
been independently verified.

## Future integration

The intended processing workflow is:

1. Acquire source data.
2. Capture provenance metadata.
3. Validate source integrity.
4. Preserve raw measurements.
5. Standardize and validate observations.
6. Join relevant weather measurements.
7. Generate forecasting features.
8. Train and evaluate forecasting models.
9. Track experiments and dataset versions using MLflow.

Dagster will orchestrate these activities.

## Observed dataset properties

Comprehensive exploratory profiling was completed
on 2026-12-07.

The dataset contains 228492 records across
30 distinct sampling points.

The observed pollutant code is 6001 and the
measurement unit is ug.m-3.

The observed measurement interval boundaries
span 2025-01-01 to 2026-01-01.

Both hourly and daily aggregations are present.

Source validity flags require interpretation before
measurements are selected for model training.

Detailed profiling findings are recorded in:

docs/learning-notes/02-data-provenance-and-parquet.md

Machine-readable profiling metadata is recorded in:

manifests/eea-exploration.json

Monitoring station identities, source licensing,
official quality flag definitions and timestamp
semantics remain subject to verification.

## Reference metadata acquisition and reconciliation

### EEA metadata snapshot

The interactive EEA metadata viewer was inaccessible
during exploration.

An alternative programmatic download endpoint was used:

https://ereporting.blob.core.windows.net/downloadservice/metadata.csv

Acquisition date: 2026-12-07.

Local path:

data/exploration/eea/metadata/metadata.csv

File size: 13,574,537 bytes.

SHA-256:

86ae1230be7eab6be56b5fd562735c431bdfb58266ee70441f12da1ce13dcf15

### Metadata profiling results

- Metadata columns: 25
- Total metadata records: 44,523
- Countries: 38
- Namespaces: 43
- Distinct pollutant labels: 164
- Portuguese metadata records: 706
- Portuguese stations: 107
- Portuguese sampling points: 706
- Portuguese pollutant labels: 30
- Portuguese PM2.5 sampling points: 27
- Valid Portuguese PM2.5 coordinate pairs: 0

The metadata was initially parsed as VARCHAR fields to
support schema discovery and missing-value investigation.

### Measurement reconciliation

The historical measurement archive contained 30 sampling
points and 228,492 observations.

The reconciliation identified:

- 21 matched historical sampling points.
- 9 unmatched historical sampling points.
- 6 metadata-only sampling points.
- 0 duplicate metadata join key groups.
- 158,047 observations with matching EEA metadata.
- 70,445 observations without matching EEA metadata.

A LEFT JOIN preserved the aggregate observation count.

An INNER JOIN would have excluded 70,445 observations.

### Geographic enrichment

APA geographic metadata was acquired as a complementary
reference source.

All 30 historical sampling points matched derived APA
station identifiers.

Geographic coverage was improved to 100 percent for the
historical archive.

EEA sampling point metadata coverage remains 70 percent.

See:

docs/data-sources/apa-station-metadata.md

### Reproducible reconciliation

```bash
uv run --locked python \
  scripts/exploration/reconcile_eea_metadata.py

uv run --locked python \
  scripts/exploration/reconcile_apa_geography.py
```

### Outstanding limitations

- Historical applicability of the metadata snapshots.
- Missing EEA sampling point classifications.
- Official validity flag definitions.
- Explicit delimiter confirmation for ingestion.
- Licensing and attribution verification.
- Recurring measurement availability.
- Full row-level enrichment validation.

## Measurement quality flag interpretation

Date: 2026-12-08

Reference:

EEA Air Quality e-Reporting implementation guidance,
version 2.0.1, page 49.

https://www.eionet.europa.eu/aqportal/doc/IPR%20guidance_2.0.1_final.pdf#page=49

### Validity

| Code | Interpretation |
|---:|---|
| 1 | Valid measurement |
| 2 | Valid, below detection limit, measured value retained |
| 3 | Valid, below detection limit, half detection limit substituted |
| -1 | Invalid or missing measurement |
| -99 | Invalid due to maintenance or calibration |

### Verification

| Code | Interpretation |
|---:|---|
| 1 | Verified |
| 2 | Preliminary verification |
| 3 | Not verified |

The implementation guidance was used because the
individual vocabulary pages were inaccessible.

These definitions should be checked against the
current vocabularies before production implementation.

### Observed quality codes

The historical archive contained validity codes
-1, 1 and 2.

All observations had verification code 1.

Codes 3 and -99 were not observed in this archive.

### Revised hourly quality policy comparison

Strict selection:

- Validity = 1
- Verification = 1
- Finite, non-null concentration

Provider-valid selection:

- Validity in (1, 2, 3)
- Verification = 1
- Finite, non-null concentration

| Metric | Strict | Provider-valid |
|---|---:|---:|
| Eligible hourly observations | 179702 | 190325 |
| Sampling points meeting 90% annual coverage | 13 | 15 |
| Olivais eligible hours | 8724 | 8724 |

The revised selection recovered 10,623 additional
hourly observations for potential modelling use.

This does not represent newly acquired measurements.

### Affected hourly sampling points

| Station code | Strict hours | Revised hours | Additional |
|---|---:|---:|---:|
| PT01048 | 3581 | 8196 | 4615 |
| PT01044 | 3291 | 7157 | 3866 |
| PT01050 | 6094 | 8236 | 2142 |

PT01048 and PT01050 newly meet the exploratory
90 percent annual coverage threshold.

### Olivais

Olivais contained no flag-2 or flag-3 observations.

The revised interpretation does not change the
previous temporal continuity or training eligibility
results.

### Reproducible profiling

```bash
uv run --locked python \
  scripts/exploration/profile_eea_validity_policy.py
```

### Architectural decision

See:

docs/decisions/0006-measurement-quality-policy.md

Source validity and model eligibility will be
represented separately.

The final treatment of below-detection-limit
measurements remains a modelling decision.

## Operational E2a acquisition feasibility

Investigation completed: 2026-12-11.

### Acquisition interface

The EEA Download Service provides a programmatic
Parquet acquisition endpoint:

https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile

The exploratory requests used:

- HTTP POST with a JSON request body.
- Country: Portugal (PT).
- Pollutant: PM2.5 (6001).
- Dataset code: 1 (E2a).
- Hourly aggregation.
- Compressed ZIP responses.

Six successful acquisitions were retained and verified.

All six archives contained 25 Parquet files and passed
ZIP integrity and SHA-256 verification.

The initial E2a files shared the same 12-column schema
as the reference E1a Parquet file.

### Historical and operational data

E1a and E2a serve different purposes:

- E1a: verified historical observations.
- E2a: operational observations that may be revised.

They should have separate acquisition workflows but
share standardisation logic where appropriate.

E1a/E2a precedence remains to be formally designed.

### API request boundaries

Exploratory requests demonstrated calendar-date
filtering behaviour.

Using request timestamps with a UTC+1 offset caused
returned calendar boundaries to shift one day earlier.

Changing the request timestamps to UTC restored the
expected start date and returned current-day data.

The initial implementation should therefore:

1. Construct broad calendar-date requests in UTC.
2. Include the current day when requesting recent data.
3. Preserve the complete raw response.
4. Normalise returned measurement timestamps.
5. Apply precise interval filtering locally.

The provider's internal filtering implementation has
not been independently established.

### Timestamp conventions

EEA hourly measurement Start and End timestamps
use a fixed UTC+1 convention.

The canonical analytical representation will be UTC.

Original source timestamps must be preserved in Bronze.

Daylight-saving adjustments must not be applied to
fixed-offset hourly measurement timestamps.

ResultTime is a provider reporting timestamp.
Its timezone and relationship to public availability
remain unresolved.

Acquisition completion timestamps are recorded in UTC.

### Observation identity

The candidate natural key is:

- Samplingpoint
- Pollutant
- AggType
- Start
- End

All investigated operational snapshots passed
candidate-key validation.

Physical archive identity and logical observation
identity must be treated separately.

Different archive checksums do not necessarily imply
different measurement contents.

### Revisions and repeated acquisitions

Two identical API requests were executed approximately
28.26 hours apart.

The earlier response contained 4,144 observations.
The later response contained 4,800 observations.

Reconciliation established:

- 3,144 identical observations.
- 974 reporting-metadata-only revisions.
- 26 measurement revisions.
- 656 new observations.
- Zero absent observation keys.

Of the 26 measurement revisions:

- 23 changed both concentration and validity.
- 2 changed validity only.
- 1 changed concentration only.

Measurement revisions affected 12 sampling points.

These findings establish the need for overlapping
acquisition windows and revision-aware reconciliation.

They do not establish a maximum provider revision delay.

### Operational quality

Operational observations included Validity values
of 1 and -99, with Verification value 3.

The operational eligibility policy remains provisional.

Zero concentrations must not automatically be
classified as invalid.

Original quality flags must be preserved.

Changes to quality flags may alter downstream
feature eligibility and require recomputation.

### Operational freshness

The corrected UTC request completed on
2026-12-11 at 10:34:25 UTC.

Olivais results:

- 81 observations.
- 79 eligible observations.
- 2 excluded observations.
- Latest measurement end: 08:00 UTC.
- Latest eligible measurement end: 06:00 UTC.
- Measurement age: 2.5737 hours.
- Eligible measurement age: 4.5737 hours.
- Complete eligible feature window: 24 of 24 hours.
- Missing eligible intervals: 0.
- Duplicate feature intervals: 0.

A complete historical feature window does not
necessarily establish current forecast readiness.

Measurement freshness, eligible freshness and temporal
completeness must be assessed independently.

### Proposed operational ingestion strategy

Initial configuration for implementation:

- Hourly acquisition.
- Rolling 72-hour routine lookback.
- Daily seven-day extended reconciliation.
- Immutable raw acquisition snapshots.
- Revision-aware observation reconciliation.
- Sampling-point-level freshness monitoring.

These are proposed defaults, not provider guarantees.

### Provenance and reproducibility

Machine-readable evidence:

manifests/eea-e2a-exploration.json

Raw acquisition archives and exploration outputs
remain excluded from Git.

The exploration scripts are retained under:

scripts/exploration/

### Outstanding limitations

- Source licensing and redistribution conditions.
- API rate limits and production reliability.
- Final operational quality policy.
- ResultTime timezone.
- E1a/E2a precedence.
- Acceptable forecasting freshness thresholds.
- Maximum observation revision delay.
- Long-term raw snapshot retention policy.

Exploratory operational acquisition feasibility has
passed. Production ingestion has not yet been
implemented or accepted.
