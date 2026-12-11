# Reference Data Integration

Date: 2026-12-08

## Learning objectives

- Programmatic data acquisition
- REST APIs and query parameters
- CSV and GeoJSON parsing
- Schema discovery
- Identifier normalisation
- Relational database normalisation
- Reference data integration
- Referential integrity
- SQL join cardinality
- Missing-value handling
- Geographic data validation
- API acquisition completeness
- Metadata provenance

## Source availability

The original EEA metadata viewer was inaccessible.

A direct programmatic download endpoint provided an
alternative acquisition method.

This demonstrated the importance of handling external
source availability and acquisition failures.

## Reference data

Measurements and station metadata represent different
entities and have different update lifecycles.

One monitoring station may contain multiple pollutant
sampling points.

One sampling point may contain many observations.

## Identifier normalisation

Different systems may represent the same entity using
different identifier formats.

APA station 3071 corresponds to EEA station PT03071.

All 24 comparable national identifiers agreed with
the proposed mapping rule.

Nine historical mappings remain pattern-based because
the corresponding EEA metadata records were missing.

## Join cardinality

The EEA metadata join matched 21 of 30 historical
sampling points.

An INNER JOIN would have excluded 70,445 observations.

A LEFT JOIN preserved the aggregate count of 228,492
observations.

Join key uniqueness was checked before enrichment.

Production enrichment will additionally validate
row-level identity and cardinality.

## Geographic data

GeoJSON represents geographic features and their
associated attributes.

Point coordinates use longitude followed by latitude.

Numeric conversion alone does not establish coordinate
validity. Coordinates must also be finite and within
appropriate geographic bounds.

## API completeness

A successful HTTP request does not guarantee that all
available records were acquired.

An independent API count confirmed that all 73 features
reported by the APA layer were downloaded.

Future acquisition code must account for pagination
and transfer limits.

## Complementary reference sources

EEA provided pollutant-specific classifications.

APA provided station names and geographic coordinates.

Combining both sources improved geographic coverage
from zero to 100 percent for the historical archive.

EEA metadata coverage remained 70 percent.

Missing information must remain distinguishable from
verified information.

## Architectural implications

Reference data should be acquired independently from
measurement data.

Raw source snapshots should remain unchanged.

Silver processing should validate identifiers,
normalise schemas and reconcile reference sources.

General enrichment should preserve unmatched
measurements and expose match status.

Gold datasets should explicitly select records suitable
for the forecasting objective.

## Outstanding work

- Official validity flag interpretation.
- Temporal continuity and consecutive gap analysis.
- Recurring measurement acquisition.
- Weather data feasibility.
- Historical metadata applicability.
- Licensing and attribution.
- Final forecasting station selection.
