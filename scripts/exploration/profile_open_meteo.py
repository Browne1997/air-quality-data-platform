import json
import math

from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "data/exploration/open-meteo/historical"
    / "olivais-era5.json"
)

VARIABLES = {
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "dew_point_2m": "°C",
    "precipitation": "mm",
    "surface_pressure": "hPa",
    "wind_speed_10m": "m/s",
    "wind_direction_10m": "°",
    "cloud_cover": "%",
}


def main():

    data = json.loads(DATA_PATH.read_text())

    assert not data.get("error", False)
    assert data["utc_offset_seconds"] == 0

    hourly = data["hourly"]
    timestamps = hourly["time"]

    assert set(hourly) == {"time", *VARIABLES}

    assert len(timestamps) == 8808
    assert len(set(timestamps)) == 8808

    for variable, expected_unit in VARIABLES.items():

        assert len(hourly[variable]) == len(timestamps)

        assert (
            data["hourly_units"][variable]
            == expected_unit
        )

    print("=== Structural and unit validation ===")
    print("PASS")

    # Interpret naive source timestamps as UTC,
    # after checking the response UTC offset.

    parsed_times = [
        datetime.fromisoformat(value).replace(
            tzinfo=timezone.utc
        )
        for value in timestamps
    ]

    expected_start = datetime(
        2024, 12, 31, tzinfo=timezone.utc
    )

    expected_times = [
        expected_start + timedelta(hours=index)
        for index in range(8808)
    ]

    assert parsed_times == expected_times

    print("\n=== Hourly temporal continuity ===")
    print("Expected intervals:", len(expected_times))
    print("Observed intervals:", len(parsed_times))
    print("Missing intervals: 0")
    print("Duplicate intervals: 0")
    print("Unexpected intervals: 0")
    print("Temporal continuity: PASS")

    # Validate numeric types and finite values
    # before loading into DuckDB.

    rows = []

    for index, timestamp in enumerate(parsed_times):

        values = []

        for variable in VARIABLES:

            value = hourly[variable][index]

            assert (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
            ), (variable, timestamp, value)

            assert math.isfinite(value), (
                variable, timestamp, value
            )

            values.append(value)

        rows.append((timestamp, *values))

    print("\n=== Numeric validation ===")
    print("All weather values numeric and finite: PASS")

    connection = duckdb.connect(":memory:")

    connection.execute("SET TimeZone = 'UTC'")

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

    print("\n=== DuckDB table schema ===")

    connection.sql("""
        DESCRIBE weather
    """).show()

    print("\n=== Transformed table accounting ===")

    connection.sql("""
        SELECT
            COUNT(*) AS records,
            COUNT(DISTINCT valid_time_utc)
                AS distinct_timestamps,
            MIN(valid_time_utc) AS earliest,
            MAX(valid_time_utc) AS latest
        FROM weather
    """).show(max_width=180)

    connection.execute("""
        CREATE VIEW weather_2025 AS
        SELECT *
        FROM weather
        WHERE valid_time_utc >=
            TIMESTAMPTZ '2025-01-01 00:00:00+00'
        AND valid_time_utc <
            TIMESTAMPTZ '2026-01-01 00:00:00+00'
    """)

    count_2025 = connection.sql("""
        SELECT COUNT(*)
        FROM weather_2025
    """).fetchall()[0][0]

    assert count_2025 == 8760

    print("\n=== UTC calendar year 2025 ===")
    print("Records:", count_2025)
    print("Expected: 8760")
    print("Coverage: PASS")

    print("\n=== Weather variable statistics ===")

    queries = []

    for variable, unit in VARIABLES.items():

        queries.append(f"""
            SELECT
                '{variable}' AS variable,
                '{unit}' AS unit,
                COUNT(*) AS records,
                ROUND(MIN({variable}), 3) AS minimum,
                ROUND(AVG({variable}), 3) AS mean,
                ROUND(MEDIAN({variable}), 3) AS median,
                ROUND(MAX({variable}), 3) AS maximum,
                ROUND(STDDEV_POP({variable}), 3)
                    AS stddev
            FROM weather_2025
        """)

    connection.sql(
        " UNION ALL ".join(queries)
    ).show(max_rows=20, max_width=200)

    print("\n=== Physical range checks ===")

    checks = {
        "humidity_outside_0_100": """
            relative_humidity_2m < 0
            OR relative_humidity_2m > 100
        """,
        "negative_precipitation": """
            precipitation < 0
        """,
        "nonpositive_surface_pressure": """
            surface_pressure <= 0
        """,
        "negative_wind_speed": """
            wind_speed_10m < 0
        """,
        "wind_direction_outside_0_360": """
            wind_direction_10m < 0
            OR wind_direction_10m > 360
        """,
        "cloud_cover_outside_0_100": """
            cloud_cover < 0
            OR cloud_cover > 100
        """
    }

    for name, condition in checks.items():

        count = connection.sql(f"""
            SELECT COUNT(*)
            FROM weather
            WHERE {condition}
        """).fetchall()[0][0]

        print(f"{name}: {count}")

        assert count == 0, name

    print("Physical range checks: PASS")

    print("\n=== Additional diagnostic checks ===")

    connection.sql("""
        SELECT
            COUNT(*) FILTER (
                WHERE dew_point_2m > temperature_2m
            ) AS dew_point_above_temperature,

            COUNT(*) FILTER (
                WHERE precipitation = 0
            ) AS dry_hours,

            COUNT(*) FILTER (
                WHERE precipitation > 0
            ) AS precipitation_hours,

            COUNT(*) FILTER (
                WHERE wind_speed_10m = 0
            ) AS zero_wind_hours

        FROM weather_2025
    """).show(max_width=180)

    print("\n=== Monthly weather profile ===")

    connection.sql("""
        SELECT
            MONTH(valid_time_utc) AS month,
            COUNT(*) AS hours,

            ROUND(AVG(temperature_2m), 2)
                AS mean_temperature,

            ROUND(AVG(relative_humidity_2m), 2)
                AS mean_humidity,

            ROUND(SUM(precipitation), 2)
                AS precipitation_mm,

            ROUND(AVG(wind_speed_10m), 2)
                AS mean_wind_speed,

            ROUND(AVG(surface_pressure), 2)
                AS mean_surface_pressure

        FROM weather_2025
        GROUP BY 1
        ORDER BY 1
    """).show(max_rows=20, max_width=200)

    print("\n=== First five transformed records ===")

    connection.sql("""
        SELECT *
        FROM weather
        ORDER BY valid_time_utc
        LIMIT 5
    """).show(max_width=240)

    connection.close()

    print("\nOPEN-METEO WEATHER QUALITY PROFILE COMPLETE")


if __name__ == "__main__":
    main()
