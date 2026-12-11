"""Compare strict and provider-valid EEA quality policies."""

import duckdb

from profile_eea import DATA_DIRECTORY, run_query


EXPECTED_HOURS = 8760


def main():

    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError("No measurement files found")

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
        ).create_view("observations")

        run_query(
            connection,
            "1. Observed quality flag combinations",
            """
            SELECT
                AggType,
                Validity,
                Verification,
                COUNT(*) AS records
            FROM observations
            GROUP BY AggType, Validity, Verification
            ORDER BY AggType, Validity, Verification
            """,
        )

        connection.execute("""
            CREATE VIEW hourly_quality AS
            SELECT
                Samplingpoint,
                Start,
                Value,
                Validity,
                Verification,

                (
                    Validity = 1
                    AND Verification = 1
                    AND Value IS NOT NULL
                    AND isfinite(CAST(Value AS DOUBLE))
                ) AS strict_eligible,

                (
                    Validity IN (1, 2, 3)
                    AND Verification = 1
                    AND Value IS NOT NULL
                    AND isfinite(CAST(Value AS DOUBLE))
                ) AS provider_valid_eligible

            FROM observations
            WHERE AggType = 'hour'
              AND Pollutant = 6001
              AND Start >= TIMESTAMP '2025-01-01'
              AND Start < TIMESTAMP '2026-01-01'
        """)

        run_query(
            connection,
            "2. Nationwide policy comparison",
            """
            SELECT
                COUNT(*) AS hourly_records,

                COUNT(*) FILTER (
                    WHERE strict_eligible
                ) AS strict_records,

                COUNT(*) FILTER (
                    WHERE provider_valid_eligible
                ) AS provider_valid_records,

                COUNT(*) FILTER (
                    WHERE provider_valid_eligible
                      AND NOT strict_eligible
                ) AS additional_records

            FROM hourly_quality
            """,
        )

        connection.execute("""
            CREATE VIEW station_policy_comparison AS
            SELECT
                Samplingpoint,

                COUNT(*) AS records,

                COUNT(*) FILTER (
                    WHERE strict_eligible
                ) AS strict_hours,

                COUNT(*) FILTER (
                    WHERE provider_valid_eligible
                ) AS provider_valid_hours,

                COUNT(*) FILTER (
                    WHERE provider_valid_eligible
                      AND NOT strict_eligible
                ) AS additional_hours

            FROM hourly_quality
            GROUP BY Samplingpoint
        """)

        run_query(
            connection,
            "3. Revised station coverage rankings",
            f"""
            SELECT
                Samplingpoint,
                records,
                strict_hours,
                provider_valid_hours,
                additional_hours,

                ROUND(
                    100.0 * strict_hours / {EXPECTED_HOURS},
                    2
                ) AS strict_pct,

                ROUND(
                    100.0 * provider_valid_hours
                    / {EXPECTED_HOURS},
                    2
                ) AS provider_valid_pct

            FROM station_policy_comparison
            ORDER BY provider_valid_pct DESC, Samplingpoint
            """,
        )

        run_query(
            connection,
            "4. Stations affected by revised interpretation",
            """
            SELECT *
            FROM station_policy_comparison
            WHERE additional_hours > 0
            ORDER BY additional_hours DESC
            """,
        )

        run_query(
            connection,
            "5. Coverage threshold comparison",
            f"""
            SELECT
                COUNT(*) FILTER (
                    WHERE strict_hours >=
                          {EXPECTED_HOURS} * 0.90
                ) AS strict_points_above_threshold,

                COUNT(*) FILTER (
                    WHERE provider_valid_hours >=
                          {EXPECTED_HOURS} * 0.90
                ) AS revised_points_above_threshold

            FROM station_policy_comparison
            """,
        )

        run_query(
            connection,
            "6. Olivais policy comparison",
            """
            SELECT *
            FROM station_policy_comparison
            WHERE Samplingpoint =
                  'PT/SPO-PT03071_06001_100'
            """,
        )

    print("\nVALIDITY POLICY COMPARISON COMPLETE")


if __name__ == "__main__":
    main()
