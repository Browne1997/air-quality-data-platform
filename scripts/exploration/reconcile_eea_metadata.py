"""Reconcile EEA observations against reference metadata."""

from pathlib import Path

import duckdb

from profile_eea import DATA_DIRECTORY, run_query


PROJECT_ROOT = Path(__file__).resolve().parents[2]

METADATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "exploration"
    / "eea"
    / "metadata"
    / "metadata.csv"
)


def main():
    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError("No measurement files found")

    if not METADATA_PATH.is_file():
        raise FileNotFoundError(METADATA_PATH)

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
        ).create_view("observations")

        connection.read_csv(
            str(METADATA_PATH),
            header=True,
            all_varchar=True,
        ).create_view("metadata")

        connection.execute("""
            CREATE VIEW measurement_points AS
            SELECT
                Samplingpoint AS original_identifier,
                split_part(
                    Samplingpoint, '/', 1
                ) AS country_code,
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
            FROM metadata
            WHERE Countrycode = 'PT'
              AND regexp_extract(
                  AirPollutantCode, '[0-9]+$', 0
              ) = '6001'
        """)

        run_query(
            connection,
            "1. Measurement identifier structure",
            """
            SELECT *
            FROM measurement_points
            ORDER BY sampling_point
            """,
        )

        run_query(
            connection,
            "2. Metadata join key uniqueness",
            """
            SELECT
                Countrycode,
                SamplingPoint,
                COUNT(*) AS occurrences
            FROM pm25_metadata
            GROUP BY 1, 2
            HAVING COUNT(*) > 1
            """,
        )

        run_query(
            connection,
            "3. Reconciliation summary",
            """
            SELECT
                COUNT(DISTINCT m.original_identifier)
                    AS measurement_points,
                COUNT(DISTINCT m.original_identifier)
                    FILTER (
                        WHERE r.SamplingPoint IS NOT NULL
                    ) AS matched_points,
                COUNT(DISTINCT m.original_identifier)
                    FILTER (
                        WHERE r.SamplingPoint IS NULL
                    ) AS unmatched_points,
                SUM(m.records) AS joined_records,
                SUM(m.records) FILTER (
                    WHERE r.SamplingPoint IS NULL
                ) AS unmatched_records
            FROM measurement_points m
            LEFT JOIN pm25_metadata r
                ON m.country_code = r.Countrycode
                AND m.sampling_point = r.SamplingPoint
            """,
        )

        run_query(
            connection,
            "4. Measurements without metadata",
            """
            SELECT
                m.original_identifier,
                m.aggregation,
                m.records,
                m.flag_1_records
            FROM measurement_points m
            LEFT JOIN pm25_metadata r
                ON m.country_code = r.Countrycode
                AND m.sampling_point = r.SamplingPoint
            WHERE r.SamplingPoint IS NULL
            ORDER BY m.original_identifier
            """,
        )

        run_query(
            connection,
            "5. Metadata without measurements",
            """
            SELECT
                r.AirQualityStationEoICode
                    AS station_code,
                r.SamplingPoint,
                r.AirQualityStationType
                    AS station_type,
                r.AirQualityStationArea
                    AS station_area
            FROM pm25_metadata r
            LEFT JOIN measurement_points m
                ON m.country_code = r.Countrycode
                AND m.sampling_point = r.SamplingPoint
            WHERE m.original_identifier IS NULL
            ORDER BY station_code
            """,
        )

        run_query(
            connection,
            "6. Matched hourly station candidates",
            """
            SELECT
                r.AirQualityStationEoICode
                    AS station_code,
                m.records,
                m.flag_1_records,
                ROUND(
                    100.0 * m.flag_1_records / 8760,
                    2
                ) AS annual_coverage_pct,
                r.AirQualityStationType
                    AS station_type,
                r.AirQualityStationArea
                    AS station_area,
                r.MeasurementType,
                r.Longitude,
                r.Latitude
            FROM measurement_points m
            INNER JOIN pm25_metadata r
                ON m.country_code = r.Countrycode
                AND m.sampling_point = r.SamplingPoint
            WHERE m.aggregation = 'hour'
            ORDER BY annual_coverage_pct DESC
            """,
        )

        run_query(
            connection,
            "7. Geographic metadata completeness",
            """
            WITH coordinates AS (
                SELECT
                    TRY_CAST(Longitude AS DOUBLE)
                        AS longitude,
                    TRY_CAST(Latitude AS DOUBLE)
                        AS latitude
                FROM pm25_metadata
            )
            SELECT
                COUNT(*) AS metadata_records,
                COUNT(*) FILTER (
                    WHERE longitude BETWEEN -180 AND 180
                      AND latitude BETWEEN -90 AND 90
                      AND isfinite(longitude)
                      AND isfinite(latitude)
                ) AS valid_coordinate_pairs,
                COUNT(*) FILTER (
                    WHERE longitude IS NULL
                       OR latitude IS NULL
                       OR NOT isfinite(longitude)
                       OR NOT isfinite(latitude)
                ) AS missing_or_nonfinite_pairs
            FROM coordinates
            """,
        )

        run_query(
            connection,
            "8. Join cardinality verification",
            """
            WITH joined AS (
                SELECT m.records
                FROM measurement_points m
                LEFT JOIN pm25_metadata r
                    ON m.country_code = r.Countrycode
                    AND m.sampling_point = r.SamplingPoint
            )
            SELECT
                (SELECT COUNT(*) FROM observations)
                    AS original_records,
                (SELECT SUM(records) FROM joined)
                    AS joined_records,
                (SELECT COUNT(*) FROM observations)
                    = (SELECT SUM(records) FROM joined)
                    AS record_count_preserved
            """,
        )

    print("\nMETADATA RECONCILIATION COMPLETE")


if __name__ == "__main__":
    main()
