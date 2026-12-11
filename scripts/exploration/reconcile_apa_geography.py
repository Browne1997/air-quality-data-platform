"""Reconcile EEA measurements with APA geographic metadata."""

import json
import math
from pathlib import Path

import duckdb

from profile_eea import DATA_DIRECTORY, run_query
from reconcile_eea_metadata import METADATA_PATH


PROJECT_ROOT = Path(__file__).resolve().parents[2]

APA_PATH = (
    PROJECT_ROOT
    / "data"
    / "exploration"
    / "apa"
    / "metadata"
    / "stations.geojson"
)


def load_apa_stations():
    """Extract and validate APA station reference records."""

    data = json.loads(
        APA_PATH.read_text(encoding="utf-8")
    )

    if data.get("type") != "FeatureCollection":
        raise ValueError("Invalid GeoJSON collection")

    stations = []

    for feature in data["features"]:

        properties = feature["properties"]
        geometry = feature.get("geometry")

        if not geometry or geometry["type"] != "Point":
            raise ValueError("Invalid station geometry")

        longitude, latitude = geometry["coordinates"]

        if not (
            math.isfinite(longitude)
            and math.isfinite(latitude)
            and -180 <= longitude <= 180
            and -90 <= latitude <= 90
        ):
            raise ValueError("Invalid station coordinates")

        apa_id = int(properties["rede_m_id"])

        if not 0 < apa_id <= 99999:
            raise ValueError("Unexpected APA identifier")

        station_code = f"PT{apa_id:05d}"

        stations.append((
            apa_id,
            station_code,
            properties.get("nome"),
            properties.get("local_impl"),
            longitude,
            latitude,
        ))

    codes = [station[1] for station in stations]

    if len(codes) != len(set(codes)):
        raise ValueError("Duplicate APA station codes")

    if not stations:
        raise ValueError("No APA stations found")

    return stations


def main():

    stations = load_apa_stations()

    print("=== APA geographic validation ===")
    print(f"Station records: {len(stations)}")
    print("Coordinate validation: PASS")
    print("Normalised identifier uniqueness: PASS")

    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError("No measurement files found")

    with duckdb.connect(":memory:") as connection:

        connection.execute("""
            CREATE TABLE apa_stations (
                apa_station_id INTEGER,
                station_code VARCHAR PRIMARY KEY,
                station_name VARCHAR,
                station_address VARCHAR,
                longitude DOUBLE,
                latitude DOUBLE
            )
        """)

        connection.executemany(
            """
            INSERT INTO apa_stations
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            stations,
        )

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
        ).create_view("observations")

        connection.read_csv(
            str(METADATA_PATH),
            header=True,
            all_varchar=True,
        ).create_view("eea_metadata")

        connection.execute("""
            CREATE VIEW measurement_points AS
            SELECT
                Samplingpoint AS original_identifier,
                regexp_extract(
                    Samplingpoint,
                    '^PT/SPO-(PT[0-9]{5})_06001_[0-9]+$',
                    1
                ) AS station_code,
                split_part(
                    Samplingpoint, '/', 2
                ) AS sampling_point,
                AggType AS aggregation,
                COUNT(*) AS records,
                COUNT(*) FILTER (
                    WHERE Validity = 1
                      AND Verification = 1
                ) AS flag_1_records
            FROM observations
            GROUP BY 1, 2, 3, 4
        """)

        connection.execute("""
            CREATE VIEW pm25_metadata AS
            SELECT *
            FROM eea_metadata
            WHERE Countrycode = 'PT'
              AND regexp_extract(
                  AirPollutantCode, '[0-9]+$', 0
              ) = '6001'
        """)

        run_query(
            connection,
            "1. Unrecognised measurement identifiers",
            """
            SELECT *
            FROM measurement_points
            WHERE station_code = ''
            """,
        )

        run_query(
            connection,
            "2. EEA national identifier comparison",
            """
            SELECT
                e.AirQualityStationEoICode AS eea_code,
                e.AirQualityStationNatCode AS national_code,
                a.apa_station_id,
                a.station_name,
                CASE
                    WHEN TRY_CAST(
                        e.AirQualityStationNatCode AS INTEGER
                    ) = a.apa_station_id
                    THEN 'MATCH'
                    WHEN a.apa_station_id IS NULL
                    THEN 'APA_MISSING'
                    WHEN TRY_CAST(
                        e.AirQualityStationNatCode AS INTEGER
                    ) IS NULL
                    THEN 'NOT_NUMERIC_OR_MISSING'
                    ELSE 'DIFFERENT'
                END AS national_id_check
            FROM pm25_metadata e
            LEFT JOIN apa_stations a
                ON e.AirQualityStationEoICode
                   = a.station_code
            ORDER BY eea_code
            """,
        )

        connection.execute("""
            CREATE VIEW enriched_points AS
            SELECT
                m.*,
                a.apa_station_id,
                a.station_name,
                a.station_address,
                a.longitude,
                a.latitude,
                e.AirQualityStationType AS station_type,
                e.AirQualityStationArea AS station_area,
                e.MeasurementType AS measurement_type,
                e.SamplingPoint IS NOT NULL
                    AS eea_metadata_matched,
                a.station_code IS NOT NULL
                    AS apa_geography_matched
            FROM measurement_points m
            LEFT JOIN pm25_metadata e
                ON m.sampling_point = e.SamplingPoint
            LEFT JOIN apa_stations a
                ON m.station_code = a.station_code
        """)

        run_query(
            connection,
            "3. Geographic reconciliation summary",
            """
            SELECT
                COUNT(DISTINCT original_identifier)
                    AS sampling_points,
                COUNT(DISTINCT station_code)
                    FILTER (WHERE station_code <> '')
                    AS derived_station_codes,
                COUNT(DISTINCT original_identifier)
                    FILTER (WHERE apa_geography_matched)
                    AS geographic_matches,
                COUNT(DISTINCT original_identifier)
                    FILTER (WHERE NOT apa_geography_matched)
                    AS geographic_unmatched,
                COUNT(DISTINCT original_identifier)
                    FILTER (
                        WHERE apa_geography_matched
                          AND eea_metadata_matched
                    ) AS both_sources_matched,
                SUM(records) AS joined_records
            FROM enriched_points
            """,
        )

        run_query(
            connection,
            "4. Historical stations without geography",
            """
            SELECT
                original_identifier,
                station_code,
                records
            FROM enriched_points
            WHERE NOT apa_geography_matched
            """,
        )

        run_query(
            connection,
            "5. Geography recovered without EEA metadata",
            """
            SELECT
                station_code,
                station_name,
                longitude,
                latitude,
                records
            FROM enriched_points
            WHERE apa_geography_matched
              AND NOT eea_metadata_matched
            ORDER BY station_code
            """,
        )

        run_query(
            connection,
            "6. Enriched hourly station catalogue",
            """
            SELECT
                station_code,
                station_name,
                ROUND(longitude, 6) AS longitude,
                ROUND(latitude, 6) AS latitude,
                station_type,
                station_area,
                ROUND(
                    100.0 * flag_1_records / 8760,
                    2
                ) AS annual_coverage_pct
            FROM enriched_points
            WHERE aggregation = 'hour'
            ORDER BY annual_coverage_pct DESC
            """,
        )

        run_query(
            connection,
            "7. Observation cardinality verification",
            """
            SELECT
                (SELECT COUNT(*) FROM observations)
                    AS original_records,
                (SELECT SUM(records) FROM enriched_points)
                    AS joined_records,
                (SELECT COUNT(*) FROM observations)
                    = (SELECT SUM(records)
                       FROM enriched_points)
                    AS record_count_preserved
            """,
        )

    print("\nAPA GEOGRAPHIC RECONCILIATION COMPLETE")


if __name__ == "__main__":
    main()
