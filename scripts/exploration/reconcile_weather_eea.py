import json
import math

from datetime import datetime, timezone
from pathlib import Path

import duckdb

from profile_open_meteo import DATA_PATH, VARIABLES
from profile_eea import DATA_DIRECTORY


OLIVAIS = "PT/SPO-PT03071_06001_100"


def main():

    connection = duckdb.connect(":memory:")
    connection.execute("SET TimeZone = 'UTC'")

    # Load and validate historical weather.

    data = json.loads(DATA_PATH.read_text())

    assert data["utc_offset_seconds"] == 0

    hourly = data["hourly"]
    timestamps = hourly["time"]

    assert len(timestamps) == 8808
    assert len(set(timestamps)) == 8808

    for variable in VARIABLES:
        assert len(hourly[variable]) == len(timestamps)

    rows = []

    for index, timestamp in enumerate(timestamps):

        valid_time = datetime.fromisoformat(
            timestamp
        ).replace(tzinfo=timezone.utc)

        values = [
            hourly[variable][index]
            for variable in VARIABLES
        ]

        assert all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            for value in values
        )

        rows.append((valid_time, *values))

    columns = ", ".join(
        f"{variable} DOUBLE NOT NULL"
        for variable in VARIABLES
    )

    connection.execute(f"""
        CREATE TABLE weather (
            valid_time_utc TIMESTAMPTZ PRIMARY KEY,
            {columns}
        )
    """)

    placeholders = ", ".join(
        "?" for _ in range(1 + len(VARIABLES))
    )

    connection.executemany(
        f"INSERT INTO weather VALUES ({placeholders})",
        rows
    )

    # Load historical Olivais PM2.5.

    files = sorted(DATA_DIRECTORY.glob("*.parquet"))

    assert files, "No EEA Parquet files found"

    connection.read_parquet(
        [str(file) for file in files],
        union_by_name=True
    ).create_view("eea_raw")

    connection.execute("""
        CREATE TABLE air_quality AS
        SELECT
            Samplingpoint AS sampling_point,
            Pollutant AS pollutant_code,

            "Start" AS source_start,
            "End" AS source_end,

            (
                "Start" - INTERVAL '1 hour'
            ) AT TIME ZONE 'UTC'
                AS measurement_start_utc,

            (
                "End" - INTERVAL '1 hour'
            ) AT TIME ZONE 'UTC'
                AS measurement_end_utc,

            CAST(Value AS DOUBLE) AS pm25,
            Validity AS validity,
            Verification AS verification,

            COALESCE(
                Validity = 1
                AND Verification = 1
                AND Value IS NOT NULL
                AND isfinite(CAST(Value AS DOUBLE)),
                FALSE
            ) AS eligible

        FROM eea_raw

        WHERE Samplingpoint = ?
          AND Pollutant = 6001
          AND AggType = 'hour'
          AND "Start" >= TIMESTAMP '2025-01-01'
          AND "Start" < TIMESTAMP '2026-01-01'
    """, [OLIVAIS])

    print("=== 1. Source table accounting ===")

    connection.sql("""
        SELECT
            'weather' AS dataset,
            COUNT(*) AS records
        FROM weather

        UNION ALL

        SELECT
            'air_quality',
            COUNT(*)
        FROM air_quality
    """).show()

    aq_count, eligible_count = connection.sql("""
        SELECT
            COUNT(*),
            COUNT(*) FILTER (WHERE eligible)
        FROM air_quality
    """).fetchall()[0]

    assert aq_count == 8760
    assert eligible_count == 8724

    print("\n=== 2. Air-quality interval validation ===")

    invalid_intervals, duplicate_ends = connection.sql("""
        SELECT
            COUNT(*) FILTER (
                WHERE measurement_end_utc
                    IS DISTINCT FROM
                    measurement_start_utc
                    + INTERVAL '1 hour'
            ),
            COUNT(*) -
                COUNT(DISTINCT measurement_end_utc)
        FROM air_quality
    """).fetchall()[0]

    assert invalid_intervals == 0
    assert duplicate_ends == 0

    print("Invalid intervals:", invalid_intervals)
    print("Duplicate or null end timestamps:", duplicate_ends)
    print("Interval validation: PASS")

    print("\n=== 3. Normalised temporal coverage ===")

    connection.sql("""
        SELECT
            MIN(source_start) AS source_first_start,
            MAX(source_end) AS source_last_end,
            MIN(measurement_start_utc) AS utc_first_start,
            MAX(measurement_end_utc) AS utc_last_end
        FROM air_quality
    """).show(max_width=220)

    print("\n=== 4. Start versus end join coverage ===")

    connection.sql("""
        SELECT
            'measurement_start' AS join_strategy,
            COUNT(*) AS total_rows,
            COUNT(w.valid_time_utc) AS matched_rows,
            COUNT(*) FILTER (
                WHERE w.valid_time_utc IS NULL
            ) AS unmatched_rows

        FROM air_quality a
        LEFT JOIN weather w
            ON a.measurement_start_utc
                = w.valid_time_utc

        UNION ALL

        SELECT
            'measurement_end',
            COUNT(*),
            COUNT(w.valid_time_utc),
            COUNT(*) FILTER (
                WHERE w.valid_time_utc IS NULL
            )

        FROM air_quality a
        LEFT JOIN weather w
            ON a.measurement_end_utc
                = w.valid_time_utc
    """).show(max_width=180)

    # Select measurement-end alignment for
    # exploratory historical analysis.

    connection.execute("""
        CREATE TABLE joined AS

        SELECT
            a.*,
            w.*

        FROM air_quality a

        LEFT JOIN weather w
            ON a.measurement_end_utc
                = w.valid_time_utc
    """)

    print("\n=== 5. Joined dataset accounting ===")

    connection.sql("""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT measurement_end_utc)
                AS distinct_intervals,
            COUNT(valid_time_utc)
                AS matched_weather_rows,
            COUNT(*) FILTER (
                WHERE valid_time_utc IS NULL
            ) AS unmatched_weather_rows,
            COUNT(*) FILTER (
                WHERE eligible
            ) AS eligible_pm25_rows,
            COUNT(*) FILTER (
                WHERE NOT eligible
            ) AS excluded_pm25_rows
        FROM joined
    """).show(max_width=220)

    total, distinct, matched, eligible = connection.sql("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT measurement_end_utc),
            COUNT(valid_time_utc),
            COUNT(*) FILTER (WHERE eligible)
        FROM joined
    """).fetchall()[0]

    assert total == aq_count
    assert distinct == aq_count
    assert matched == aq_count
    assert eligible == eligible_count

    print("Join cardinality and accounting: PASS")

    print("\n=== 6. Dew-point anomaly ===")

    connection.sql("""
        SELECT
            valid_time_utc,
            temperature_2m,
            dew_point_2m,
            relative_humidity_2m,
            ROUND(
                dew_point_2m - temperature_2m,
                4
            ) AS difference_celsius

        FROM weather

        WHERE dew_point_2m > temperature_2m

        ORDER BY difference_celsius DESC
    """).show(max_width=180)

    print("\n=== 7. First five joined observations ===")

    connection.sql("""
        SELECT
            measurement_start_utc,
            measurement_end_utc,
            pm25,
            validity,
            eligible,
            valid_time_utc,
            temperature_2m,
            relative_humidity_2m,
            precipitation,
            wind_speed_10m

        FROM joined

        ORDER BY measurement_end_utc
        LIMIT 5
    """).show(max_width=240)

    print("\n=== 8. Monthly joined coverage ===")

    connection.sql("""
        SELECT
            MONTH(measurement_end_utc) AS month,
            COUNT(*) AS intervals,

            COUNT(*) FILTER (
                WHERE eligible
            ) AS eligible_pm25,

            COUNT(*) FILTER (
                WHERE NOT eligible
            ) AS excluded_pm25,

            COUNT(valid_time_utc)
                AS weather_matches,

            ROUND(
                AVG(pm25) FILTER (WHERE eligible),
                3
            ) AS mean_eligible_pm25

        FROM joined

        GROUP BY 1
        ORDER BY 1
    """).show(max_rows=20, max_width=180)

    print("\n=== 9. Exploratory Pearson correlations ===")

    # Exclude raw wind direction because
    # it is a circular variable.

    queries = []

    for variable in VARIABLES:

        if variable == "wind_direction_10m":
            continue

        queries.append(f"""
            SELECT
                '{variable}' AS weather_variable,
                COUNT(*) AS eligible_records,
                ROUND(
                    CORR(pm25, {variable}),
                    4
                ) AS pearson_correlation
            FROM joined
            WHERE eligible
        """)

    connection.sql(
        " UNION ALL ".join(queries)
    ).show(max_rows=20, max_width=180)

    print("\n=== 10. Circular wind features ===")

    connection.sql("""
        SELECT
            COUNT(*) AS eligible_records,

            ROUND(
                CORR(
                    pm25,
                    SIN(RADIANS(wind_direction_10m))
                ), 4
            ) AS wind_sin_correlation,

            ROUND(
                CORR(
                    pm25,
                    COS(RADIANS(wind_direction_10m))
                ), 4
            ) AS wind_cos_correlation

        FROM joined

        WHERE eligible
    """).show(max_width=180)

    print("\n=== 11. Final reconciliation summary ===")

    summary = {
        "sampling_point": OLIVAIS,
        "weather_model_requested": "era5",
        "weather_records": len(rows),
        "air_quality_records": aq_count,
        "joined_records": total,
        "matched_weather_records": matched,
        "eligible_pm25_records": eligible,
        "excluded_pm25_records": total - eligible,
        "join_key": "measurement_end_utc",
        "eea_source_timezone": "UTC+01:00",
        "canonical_timezone": "UTC",
        "weather_valid_time_timezone": "UTC",
        "join_cardinality_passed": True,
        "point_in_time_availability_verified": False,
        "training_dataset_created": False,
        "forecast_readiness_established": False
    }

    print(json.dumps(summary, indent=2))

    connection.close()

    print("\nWEATHER EEA TEMPORAL RECONCILIATION COMPLETE")


if __name__ == "__main__":
    main()
