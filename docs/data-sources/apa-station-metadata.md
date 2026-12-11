# APA Air Quality Station Metadata

## Purpose

The Portuguese Environment Agency (APA) provides geographic
reference information for Portuguese air quality monitoring
stations.

This source complements the European Environment Agency (EEA)
measurement and sampling point datasets.

## Source selection

The EEA metadata extract contained 27 Portuguese PM2.5
sampling points, but none contained usable geographic
coordinates.

An additional reference source was therefore required.

APA was selected because it is the Portuguese national
environmental reporting organisation.

## Source endpoint

ArcGIS REST API:

https://sniambgeoogc.apambiente.pt/getogc/rest/services/SNIAmb/Qualidade_do_Ar/MapServer/0

Query endpoint:

https://sniambgeoogc.apambiente.pt/getogc/rest/services/SNIAmb/Qualidade_do_Ar/MapServer/0/query

## Acquisition procedure

Acquisition date: 2026-12-08.

The dataset was acquired programmatically using curl.

```bash
mkdir -p data/exploration/apa/metadata

curl --fail --location --show-error \
  --connect-timeout 15 \
  --max-time 120 \
  --get \
  "https://sniambgeoogc.apambiente.pt/getogc/rest/services/SNIAmb/Qualidade_do_Ar/MapServer/0/query" \
  --data-urlencode "where=1=1" \
  --data-urlencode "outFields=*" \
  --data-urlencode "returnGeometry=true" \
  --data-urlencode "outSR=4326" \
  --data-urlencode "f=geojson" \
  --output data/exploration/apa/metadata/stations.geojson
```

## Source snapshot

- Format: GeoJSON
- File size: 18,024 bytes
- Feature count: 73
- Geometry type: Point
- Missing geometries: 0
- Requested coordinate reference system: EPSG:4326
- Coordinate order: longitude, latitude

SHA-256:

665fe7187741f916d9c083fa10397379238b14cf9c8f4c818220732d4b47f9da

## Acquisition completeness

The API was queried independently using
returnCountOnly=true.

The API reported 73 records, matching the 73 downloaded
features.

Pagination was not required for this snapshot.

## Available attributes

- rede_m_id: APA station identifier
- nome: station name
- local_impl: station location/address
- limite: meaning not established

The limite field is preserved in the raw source but is not
used in the exploratory reconciliation.

## Identifier normalisation

APA numeric station identifiers are provisionally mapped
to EEA station codes using:

```python
station_code = f"PT{apa_id:05d}"
```

Example:

3071 -> PT03071 -> Olivais

Of the 27 Portuguese PM2.5 metadata records:

- 24 national identifiers matched APA identifiers.
- 3 stations were absent from the APA snapshot.
- 0 conflicting comparable identifiers were identified.

## Reconciliation results

All 30 historical measurement sampling points matched
30 distinct derived APA station codes.

21 sampling points matched both reference sources.

9 sampling points matched APA but lacked EEA sampling
point metadata.

The original aggregate observation count of 228,492
was preserved.

## Reproducible exploration

```bash
uv run --locked python \
  scripts/exploration/reconcile_apa_geography.py
```

## Limitations

- The snapshot does not independently establish station
  locations during the historical measurement period.
- APA does not replace missing pollutant-specific EEA
  sampling point metadata.
- Nine historical station mappings cannot be independently
  checked against missing EEA national identifiers.
- Licensing and attribution requirements remain unverified.
- The API may change or become unavailable.
- The current snapshot is not a historical station catalogue.
- Full row-level enrichment has not yet been materialised.

## Future integration

APA acquisition will be implemented as an independent
Dagster asset with provenance, schema validation,
coordinate checks and identifier reconciliation.

The raw source snapshot will remain unchanged.
