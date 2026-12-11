"""Investigate EEA measurement quality and hourly coverage."""

import duckdb

from profile_eea import DATA_DIRECTORY, run_query


def main():
    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {DATA_DIRECTORY}"
        )

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
            filename=True,
        ).create_view("observations")

        run_query(
            connection,
            "1. Concentration statistics by validity",
            """
            SELECT
                AggType,
                Validity,
                COUNT(*) AS records,
                COUNT(*) FILTER (
                    WHERE "Value" = 0
                ) AS zero_values,
                COUNT(*) FILTER (
                    WHERE "Value" > 0
                ) AS positive_values,
                MIN("Value") AS minimum,
                ROUND(AVG("Value"), 2) AS mean,
                MAX("Value") AS maximum
            FROM observations
            GROUP BY AggType, Validity
            ORDER BY AggType, Validity
            """,
        )

        run_query(
            connection,
            "2. Hourly sampling point quality ranking",
            """
            SELECT
                Samplingpoint,
                COUNT(*) AS total_records,
                COUNT(*) FILTER (
                    WHERE Validity = 1
                ) AS flag_1,
                COUNT(*) FILTER (
                    WHERE Validity = -1
                ) AS flag_minus_1,
                COUNT(*) FILTER (
                    WHERE Validity = 2
                ) AS flag_2,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE Validity = 1
                    ) / 8760, 2
                ) AS flag_1_annual_coverage_pct
            FROM observations
            WHERE AggType = 'hour'
            GROUP BY Samplingpoint
            ORDER BY flag_1_annual_coverage_pct DESC,
                     Samplingpoint
            """,
        )

        run_query(
            connection,
            "3. Missing hourly timestamps",
            """
            WITH hourly_points AS (
                SELECT DISTINCT Samplingpoint
                FROM observations
                WHERE AggType = 'hour'
            ),
            expected_hours AS (
                SELECT
                    p.Samplingpoint,
                    h.hour_start
                FROM hourly_points p
                CROSS JOIN generate_series(
                    TIMESTAMP '2025-01-01 00:00:00',
                    TIMESTAMP '2025-12-31 23:00:00',
                    INTERVAL '1 hour'
                ) AS h(hour_start)
            )
            SELECT
                e.Samplingpoint,
                COUNT(*) AS expected_hours,
                COUNT(o."Start") AS present_hours,
                COUNT(*) FILTER (
                    WHERE o."Start" IS NULL
                ) AS missing_hours
            FROM expected_hours e
            LEFT JOIN observations o
                ON e.Samplingpoint = o.Samplingpoint
                AND e.hour_start = o."Start"
                AND o.AggType = 'hour'
            GROUP BY e.Samplingpoint
            ORDER BY missing_hours DESC,
                     e.Samplingpoint
            """,
        )

        run_query(
            connection,
            "4. Monthly quality coverage",
            """
            SELECT
                date_trunc('month', "Start") AS month,
                COUNT(*) AS hourly_records,
                COUNT(*) FILTER (
                    WHERE Validity = 1
                ) AS flag_1,
                COUNT(*) FILTER (
                    WHERE Validity = -1
                ) AS flag_minus_1,
                COUNT(*) FILTER (
                    WHERE Validity = 2
                ) AS flag_2,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE Validity = 1
                    ) / COUNT(*), 2
                ) AS flag_1_record_pct
            FROM observations
            WHERE AggType = 'hour'
            GROUP BY 1
            ORDER BY 1
            """,
        )

        run_query(
            connection,
            "5. Provisional flag-1 hourly statistics",
            """
            SELECT
                COUNT(*) AS records,
                MIN("Value") AS minimum,
                ROUND(AVG("Value"), 2) AS mean,
                ROUND(MEDIAN("Value"), 2) AS median,
                MAX("Value") AS maximum,
                COUNT(*) FILTER (
                    WHERE "Value" = 0
                ) AS zero_values
            FROM observations
            WHERE AggType = 'hour'
              AND Validity = 1
              AND Verification = 1
            """,
        )

    print("\nQUALITY PROFILING COMPLETE")


if __name__ == "__main__":
    main()
