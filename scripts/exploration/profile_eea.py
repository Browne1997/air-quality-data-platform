"""Profile the exploratory EEA air quality dataset."""

from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIRECTORY = (
    PROJECT_ROOT
    / "data"
    / "exploration"
    / "eea"
    / "extracted"
    / "E1a"
)


def run_query(connection, title, query):
    """Execute a profiling query and display its results."""
    print(f"\n=== {title} ===")

    connection.sql(query).show(
        max_rows=100,
        max_width=220,
    )


def main():
    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {DATA_DIRECTORY}"
        )

    print("=== EEA dataset profiling ===")
    print(f"Source directory: {DATA_DIRECTORY}")
    print(f"Parquet files: {len(files)}")

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
            filename=True,
        ).create_view("observations")

        run_query(
            connection,
            "1. Dataset overview",
            """
            SELECT
                COUNT(*) AS total_records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points,
                COUNT(DISTINCT Pollutant)
                    AS pollutant_count,
                MIN("Start") AS earliest_start,
                MAX("End") AS latest_end
            FROM observations
            """,
        )

        run_query(
            connection,
            "2. Pollutants and measurement units",
            """
            SELECT
                Pollutant,
                Unit,
                COUNT(*) AS records
            FROM observations
            GROUP BY Pollutant, Unit
            ORDER BY records DESC
            """,
        )

        run_query(
            connection,
            "3. Aggregation types and intervals",
            """
            SELECT
                AggType,
                date_diff(
                    'minute', "Start", "End"
                ) AS interval_minutes,
                COUNT(*) AS records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points
            FROM observations
            GROUP BY 1, 2
            ORDER BY records DESC
            """,
        )

        run_query(
            connection,
            "4. Validity and verification flags",
            """
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records
            FROM observations
            GROUP BY Validity, Verification
            ORDER BY records DESC
            """,
        )

        run_query(
            connection,
            "5. Missing values",
            """
            SELECT
                COUNT(*) AS total_records,
                COUNT(*) FILTER (
                    WHERE Samplingpoint IS NULL
                ) AS missing_samplingpoint,
                COUNT(*) FILTER (
                    WHERE Pollutant IS NULL
                ) AS missing_pollutant,
                COUNT(*) FILTER (
                    WHERE "Start" IS NULL
                ) AS missing_start,
                COUNT(*) FILTER (
                    WHERE "End" IS NULL
                ) AS missing_end,
                COUNT(*) FILTER (
                    WHERE "Value" IS NULL
                ) AS missing_value,
                COUNT(*) FILTER (
                    WHERE Unit IS NULL
                ) AS missing_unit,
                COUNT(*) FILTER (
                    WHERE Validity IS NULL
                ) AS missing_validity,
                COUNT(*) FILTER (
                    WHERE Verification IS NULL
                ) AS missing_verification,
                COUNT(*) FILTER (
                    WHERE DataCapture IS NULL
                ) AS missing_data_capture
            FROM observations
            """,
        )

        run_query(
            connection,
            "6. Concentration statistics",
            """
            SELECT
                Unit,
                COUNT("Value") AS non_null_values,
                MIN("Value") AS minimum,
                ROUND(AVG("Value"), 2) AS mean,
                ROUND(MEDIAN("Value"), 2) AS median,
                MAX("Value") AS maximum,
                COUNT(*) FILTER (
                    WHERE "Value" < 0
                ) AS negative_values,
                COUNT(*) FILTER (
                    WHERE "Value" = 0
                ) AS zero_values
            FROM observations
            GROUP BY Unit
            """,
        )

        run_query(
            connection,
            "7. Potential duplicate observation keys",
            """
            WITH duplicate_keys AS (
                SELECT
                    Samplingpoint,
                    Pollutant,
                    AggType,
                    "Start",
                    "End",
                    COUNT(*) AS occurrences
                FROM observations
                GROUP BY 1, 2, 3, 4, 5
                HAVING COUNT(*) > 1
            )
            SELECT
                COUNT(*) AS duplicate_key_groups,
                COALESCE(
                    SUM(occurrences - 1), 0
                ) AS excess_records
            FROM duplicate_keys
            """,
        )

        run_query(
            connection,
            "8. Coverage by sampling point",
            """
            SELECT
                Samplingpoint,
                AggType,
                COUNT(*) AS records,
                COUNT(DISTINCT "Start")
                    AS unique_start_times,
                COUNT("Value") AS non_null_values,
                MIN("Start") AS first_observation,
                MAX("End") AS last_observation
            FROM observations
            GROUP BY Samplingpoint, AggType
            ORDER BY records DESC, Samplingpoint
            """,
        )

        run_query(
            connection,
            "9. Result time diagnostics",
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE ResultTime IS NULL
                ) AS missing_result_time,
                COUNT(*) FILTER (
                    WHERE ResultTime < "End"
                ) AS result_before_interval_end,
                MIN(ResultTime) AS earliest_result,
                MAX(ResultTime) AS latest_result,
                ROUND(
                    MEDIAN(
                        date_diff(
                            'hour', "End", ResultTime
                        )
                    ) / 24.0, 2
                ) AS median_difference_days
            FROM observations
            """,
        )

        run_query(
            connection,
            "10. Low-record-count sampling points",
            """
            SELECT
                Samplingpoint,
                AggType,
                "Start",
                "End",
                "Value",
                Unit,
                Validity,
                Verification
            FROM observations
            WHERE Samplingpoint IN (
                SELECT Samplingpoint
                FROM observations
                GROUP BY Samplingpoint
                HAVING COUNT(*) <= 365
            )
            ORDER BY Samplingpoint, "Start"
            LIMIT 20
            """,
        )

    print("\nDATA PROFILING COMPLETE")


if __name__ == "__main__":
    main()
