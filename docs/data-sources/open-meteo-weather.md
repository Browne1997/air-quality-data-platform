# Open-Meteo Weather Data

## Purpose

Weather data provides meteorological context for the
air-quality prediction platform.

The initial machine-learning objective is to predict
hourly PM2.5 concentration 24 hours after forecast issuance.

Weather exploration was conducted on 11 December 2026
using Olivais as the provisional monitoring station.

## Provider references

- Historical Weather API:
  https://open-meteo.com/en/docs/historical-weather-api
- Historical Forecast API:
  https://open-meteo.com/en/docs/historical-forecast-api
- Single Runs API:
  https://open-meteo.com/en/docs/single-runs-api
- Forecast API:
  https://open-meteo.com/en/docs
- Model Updates:
  https://open-meteo.com/en/docs/model-updates
- ECMWF dataset reference:
  https://www.ecmwf.int/en/forecasts/datasets/set-i

## Station reference

| Attribute | Value |
|---|---|
| Station | Olivais |
| EEA station code | PT03071 |
| APA station ID | 3071 |
| Latitude | 38.769783 |
| Longitude | -9.107292 |
| Selection status | Provisional |

Weather values represent model grid locations rather than
direct measurements at the air-quality monitoring station.

## API endpoints

| Purpose | Endpoint |
|---|---|
| Historical reanalysis | https://archive-api.open-meteo.com/v1/archive |
| Individual forecast runs | https://single-runs-api.open-meteo.com/v1/forecast |
| Continuous operational forecast | https://api.open-meteo.com/v1/forecast |
| ECMWF model metadata | https://api.open-meteo.com/data/ecmwf_ifs/static/meta.json |

## Meteorological variables

| Variable | Unit |
|---|---|
| temperature_2m | Celsius |
| relative_humidity_2m | Percent |
| dew_point_2m | Celsius |
| precipitation | Millimetres |
| surface_pressure | hPa |
| wind_speed_10m | Metres per second |
| wind_direction_10m | Degrees |
| cloud_cover | Percent |

All weather requests used GMT with zero UTC offset.

Wind direction is circular. Future feature engineering
should consider sine and cosine representations rather
than ordinary arithmetic averages of direction angles.

## Historical ERA5 reanalysis

The ERA5 acquisition covered 31 December 2024 through
1 January 2026 inclusive.

Padding was included to support temporal reconciliation
at the boundaries of the 2025 air-quality dataset.

Observed results:

- 8,808 hourly records.
- 8,760 records within UTC calendar year 2025.
- No missing or duplicate hourly timestamps.
- No null weather values.
- No violations of the six tested physical range rules.
- One dew-point value exceeded temperature by 0.1 Celsius.

The dew-point anomaly was retained. Its cause was not
independently established.

Returned grid coordinates were 38.75, -9.0, approximately
9.6 km from the requested monitoring station.

Reanalysis is appropriate for retrospective analysis.
Future realised reanalysis weather must not be used as
if it were available at historical forecast issuance.

## Air-quality temporal reconciliation

EEA hourly Start and End timestamps use fixed UTC+01:00.

Hourly timestamps were converted to UTC before joining
with Open-Meteo weather data.

The exploratory join used measurement_end_utc.

Results:

- 8,760 air-quality records.
- 8,760 matching weather records.
- Zero unmatched records.
- No join cardinality expansion.
- 8,724 strict-quality eligible PM2.5 observations.
- 36 excluded PM2.5 observations.

The end-time join supports interval alignment, including
weather variables representing preceding-hour quantities.

Successful temporal alignment does not establish that
either source was available at forecast issuance.

## Archived ECMWF forecasts

Two individual ecmwf_ifs runs were acquired:

- 1 November 2025 at 00:00 UTC.
- 1 November 2025 at 12:00 UTC.

Each request returned 72 hourly records with requested
run-relative leads from zero through 71 hours.

Combined results:

- 144 forecast records.
- 84 distinct valid timestamps.
- 60 overlapping valid timestamps.
- Temperature differed at 55 overlapping timestamps.

Overlapping forecasts are distinct predictions and must
not be deduplicated using valid time alone.

Both runs contained a null precipitation value at lead
zero. This value was retained rather than replaced by zero.

A simulated point-in-time selection used an assumed
six-hour publication delay. The simulation passed its
selection rules but did not verify actual historical
availability.

Historical forecast coverage, original operational
provenance, hindcast suitability and model-version
compatibility remain unresolved.

## Continuous operational forecast

The operational Forecast API returned 72 hourly records
on 11 December 2026.

All 576 weather values were populated and finite.
The six physical range checks passed.

For an illustrative issuance at 13:00 UTC, all 24
required future weather hours were available.

The response did not expose explicit model run identity.

Consequently, the first valid timestamp must not be
interpreted as the model initialisation timestamp.

## Model metadata

The ECMWF metadata endpoint returned machine-readable
model initialisation, modification, availability,
temporal resolution and update interval information.

The persisted snapshot reported:

| Attribute | Value |
|---|---|
| Initialisation | 2026-12-11 06:00:00 UTC |
| Reported availability | 2026-12-11 12:01:13 UTC |
| Reported modification | 2026-12-11 12:01:13 UTC |
| Metadata acquisition | 2026-12-11 12:37:05 UTC |
| Availability delay | 21,673 seconds |
| Temporal resolution | 3,600 seconds |
| Update interval | 21,600 seconds |

The reported availability delay was six hours,
one minute and thirteen seconds.

This is evidence from one model run, not a universal
availability guarantee.

## Metadata-driven forecast acquisition

The saved metadata snapshot was used to discover and
request the 11 December 2026 06:00 UTC model run.

The Single Runs API returned HTTP 200.

The forecast was acquired at 12:40:48 UTC, 39 minutes
and 35 seconds after reported availability.

Validation established:

- Matching source metadata and forecast checksums.
- Correct request-to-metadata linkage.
- 72 distinct continuous hourly timestamps.
- Requested run-relative leads zero through 71.
- No unexpected null values.
- Complete 24-hour future weather coverage for the
  illustrative 13:00 UTC issuance.

The returned ECMWF grid coordinates were 38.84007,
-9.098358, approximately 7.9 km from Olivais.

These coordinates matched the archived forecast samples.

The response did not independently expose run identity.
The earliest Single Runs API availability was not tested.

## Temporal provenance

Retain distinct fields for:

- Requested model initialisation time.
- Forecast valid time.
- Forecast lead time.
- Provider-reported availability time.
- Provider-reported modification time.
- Metadata acquisition time.
- Forecast acquisition time.
- PM2.5 prediction issuance time.
- PM2.5 prediction target time.

Historical assumed availability must be distinguished
from reported or directly observed availability.

## Storage and provenance

Raw API responses are retained unchanged in:

    data/exploration/open-meteo/

The acquisition evidence includes request parameters,
response headers, acquisition timestamps and checksums.

The metadata-driven acquisition also retains a copy of
the source metadata and its original directory reference.

Machine-readable provenance is recorded in:

    manifests/open-meteo-exploration.json

Raw data and local analytical logs are excluded from Git.

## Proposed source roles

- ERA5: retrospective analysis and benchmarking.
- Archived Single Runs: candidate historical forecast
  features, subject to further suitability checks.
- Model Metadata API: operational model discovery.
- Recent Single Runs: preferred operational acquisition.
- Continuous Forecast API: alternative pathway with
  weaker explicit run-level provenance.

## Outstanding limitations

- Licensing and attribution requirements are not verified.
- API usage limits and commercial eligibility are unresolved.
- Full historical forecast coverage is not established.
- Historical operational provenance is not established.
- Historical point-in-time availability is not established.
- Model-version compatibility is not established.
- Training-serving consistency is not established.
- Physical range checks were not repeated in the final
  metadata-driven acquisition test.
- End-to-end PM2.5 forecast readiness is not established.

The completed work demonstrates acquisition feasibility,
not production readiness or predictive performance.
