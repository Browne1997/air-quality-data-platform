"""Explore temporal continuity and forecasting eligibility."""

import duckdb

from profile_eea import DATA_DIRECTORY, run_query


SAMPLING_POINT = "PT/SPO-PT03071_06001_100"

EXPECTED_HOURS = 8760
FORECAST_HORIZON = 24


def main():

    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    if not files:
        raise FileNotFoundError("No measurement files found")

    print("=== Temporal continuity profiling ===")
    print(f"Sampling point: {SAMPLING_POINT}")
    print("Station: Olivais")
    print("Historical period: 2025")
    print(f"Expected hours: {EXPECTED_HOURS}")
    print(f"Forecast horizon: {FORECAST_HORIZON} hours")
    print("Quality selection: provisional")

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            [str(file) for file in files],
            union_by_name=True,
        ).create_view("observations")

        connection.execute("""
            CREATE TEMP TABLE station_observations AS
            SELECT
                Start AS measurement_start,
                "End" AS measurement_end,
                CAST(Value AS DOUBLE) AS concentration,
                Validity AS validity,
                Verification AS verification
            FROM observations
            WHERE Samplingpoint = ?
              AND Pollutant = 6001
              AND AggType = 'hour'
              AND Start >= TIMESTAMP '2025-01-01'
              AND Start < TIMESTAMP '2026-01-01'
        """, [SAMPLING_POINT])

        # Fail before joining if timestamps are ambiguous.
        duplicate_groups = connection.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT measurement_start
                FROM station_observations
                GROUP BY measurement_start
                HAVING COUNT(*) > 1
            )
        """).fetchall()[0][0]

        assert duplicate_groups == 0, (
            "Duplicate measurement timestamps detected"
        )

        invalid_intervals = connection.execute("""
            SELECT COUNT(*)
            FROM station_observations
            WHERE measurement_end IS NULL
               OR measurement_end <>
                  measurement_start + INTERVAL '1 hour'
               OR measurement_start <>
                  date_trunc('hour', measurement_start)
        """).fetchall()[0][0]

        assert invalid_intervals == 0, (
            "Unexpected hourly measurement intervals"
        )

        print("Duplicate timestamp validation: PASS")
        print("Hourly interval validation: PASS")

        connection.execute("""
            CREATE VIEW hourly_calendar AS
            SELECT measurement_start
            FROM generate_series(
                TIMESTAMP '2025-01-01 00:00:00',
                TIMESTAMP '2025-12-31 23:00:00',
                INTERVAL '1 hour'
            ) AS calendar(measurement_start)
        """)

        connection.execute("""
            CREATE VIEW hourly_series AS
            SELECT
                c.measurement_start,
                o.concentration,
                o.validity,
                o.verification,
                CASE
                    WHEN o.measurement_start IS NULL
                        THEN 'missing_timestamp'
                    WHEN o.concentration IS NULL
                        THEN 'missing_value'
                    WHEN NOT isfinite(o.concentration)
                        THEN 'nonfinite_value'
                    WHEN o.validity IS DISTINCT FROM 1
                        THEN 'validity_excluded'
                    WHEN o.verification IS DISTINCT FROM 1
                        THEN 'verification_excluded'
                    ELSE 'usable'
                END AS quality_status
            FROM hourly_calendar c
            LEFT JOIN station_observations o
                ON c.measurement_start =
                   o.measurement_start
        """)

        calendar_count = connection.execute("""
            SELECT COUNT(*) FROM hourly_series
        """).fetchall()[0][0]

        assert calendar_count == EXPECTED_HOURS

        run_query(
            connection,
            "1. Hourly coverage summary",
            """
            SELECT
                quality_status,
                COUNT(*) AS hours,
                ROUND(
                    100.0 * COUNT(*) / 8760,
                    4
                ) AS annual_pct
            FROM hourly_series
            GROUP BY quality_status
            ORDER BY hours DESC
            """,
        )

        run_query(
            connection,
            "2. Validity and verification breakdown",
            """
            SELECT
                validity,
                verification,
                COUNT(*) AS hours,
                COUNT(*) FILTER (
                    WHERE concentration = 0
                ) AS zero_values
            FROM hourly_series
            GROUP BY validity, verification
            ORDER BY hours DESC
            """,
        )

        run_query(
            connection,
            "3. Individual excluded observations",
            """
            SELECT
                measurement_start,
                concentration,
                validity,
                verification,
                quality_status
            FROM hourly_series
            WHERE quality_status <> 'usable'
            ORDER BY measurement_start
            """,
        )

        # Identify changes between usable and excluded hours.
        connection.execute("""
            CREATE VIEW continuity_groups AS
            WITH classified AS (
                SELECT
                    *,
                    quality_status = 'usable'
                        AS is_usable
                FROM hourly_series
            ),
            boundaries AS (
                SELECT
                    *,
                    CASE
                        WHEN is_usable IS DISTINCT FROM
                            LAG(is_usable) OVER (
                                ORDER BY measurement_start
                            )
                        THEN 1
                        ELSE 0
                    END AS new_group
                FROM classified
            )
            SELECT
                *,
                SUM(new_group) OVER (
                    ORDER BY measurement_start
                    ROWS BETWEEN UNBOUNDED PRECEDING
                    AND CURRENT ROW
                ) AS group_id
            FROM boundaries
        """)

        connection.execute("""
            CREATE VIEW continuity_runs AS
            SELECT
                group_id,
                is_usable,
                MIN(measurement_start) AS start_time,
                MAX(measurement_start)
                    + INTERVAL '1 hour' AS end_time,
                COUNT(*) AS duration_hours
            FROM continuity_groups
            GROUP BY group_id, is_usable
        """)

        run_query(
            connection,
            "4. Consecutive quality-excluded gaps",
            """
            SELECT
                start_time,
                end_time,
                duration_hours
            FROM continuity_runs
            WHERE NOT is_usable
            ORDER BY duration_hours DESC, start_time
            """,
        )

        run_query(
            connection,
            "5. Continuity summary",
            """
            SELECT
                CASE
                    WHEN is_usable THEN 'usable'
                    ELSE 'excluded'
                END AS run_type,
                COUNT(*) AS number_of_runs,
                SUM(duration_hours) AS total_hours,
                MIN(duration_hours) AS shortest_run,
                MAX(duration_hours) AS longest_run,
                ROUND(
                    AVG(duration_hours), 2
                ) AS mean_run_hours
            FROM continuity_runs
            GROUP BY is_usable
            ORDER BY is_usable DESC
            """,
        )

        run_query(
            connection,
            "6. Monthly usable coverage",
            """
            SELECT
                strftime(
                    measurement_start, '%Y-%m'
                ) AS month,
                COUNT(*) AS expected_hours,
                COUNT(*) FILTER (
                    WHERE quality_status = 'usable'
                ) AS usable_hours,
                COUNT(*) FILTER (
                    WHERE quality_status <> 'usable'
                ) AS excluded_hours,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE quality_status = 'usable'
                    ) / COUNT(*),
                    2
                ) AS coverage_pct
            FROM hourly_series
            GROUP BY 1
            ORDER BY 1
            """,
        )

        # Compare alternative complete-history requirements.
        for window_hours in (1, 24, 72, 168):

            preceding = window_hours - 1

            run_query(
                connection,
                (
                    f"7. Training eligibility: "
                    f"{window_hours}h history, "
                    f"{FORECAST_HORIZON}h horizon"
                ),
                f"""
                WITH windows AS (
                    SELECT
                        measurement_start,

                        COUNT(*) OVER (
                            ORDER BY measurement_start
                            ROWS BETWEEN {preceding}
                            PRECEDING AND CURRENT ROW
                        ) AS history_hours,

                        COUNT(*) FILTER (
                            WHERE quality_status = 'usable'
                        ) OVER (
                            ORDER BY measurement_start
                            ROWS BETWEEN {preceding}
                            PRECEDING AND CURRENT ROW
                        ) AS usable_history_hours,

                        LEAD(
                            measurement_start,
                            {FORECAST_HORIZON}
                        ) OVER (
                            ORDER BY measurement_start
                        ) AS target_timestamp,

                        LEAD(
                            quality_status,
                            {FORECAST_HORIZON}
                        ) OVER (
                            ORDER BY measurement_start
                        ) AS target_quality

                    FROM hourly_series
                ),
                eligible_boundaries AS (
                    SELECT *
                    FROM windows
                    WHERE history_hours = {window_hours}
                      AND target_timestamp IS NOT NULL
                )
                SELECT
                    {window_hours} AS history_window_hours,

                    {FORECAST_HORIZON} AS horizon_hours,

                    COUNT(*) AS potential_samples,

                    COUNT(*) FILTER (
                        WHERE usable_history_hours
                            = {window_hours}
                    ) AS complete_history_samples,

                    COUNT(*) FILTER (
                        WHERE target_quality = 'usable'
                    ) AS usable_target_samples,

                    COUNT(*) FILTER (
                        WHERE usable_history_hours
                            = {window_hours}
                          AND target_quality = 'usable'
                    ) AS eligible_samples,

                    COUNT(*) FILTER (
                        WHERE usable_history_hours
                            <> {window_hours}
                           OR target_quality <> 'usable'
                    ) AS excluded_samples,

                    ROUND(
                        100.0 * COUNT(*) FILTER (
                            WHERE usable_history_hours
                                = {window_hours}
                              AND target_quality = 'usable'
                        ) / NULLIF(COUNT(*), 0),
                        2
                    ) AS eligible_pct

                FROM eligible_boundaries
                """,
            )

    print("\nTEMPORAL CONTINUITY PROFILING COMPLETE")


if __name__ == "__main__":
    main()
