import hashlib
import json
import math

from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

from profile_open_meteo import VARIABLES


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RUN_ROOT = (
    PROJECT_ROOT
    / "data/exploration/open-meteo/single-runs"
)

RUNS = {
    "20251101T0000Z": datetime(
        2025, 11, 1, 0, tzinfo=timezone.utc
    ),
    "20251101T1200Z": datetime(
        2025, 11, 1, 12, tzinfo=timezone.utc
    ),
}

# Illustrative availability assumption only.
ASSUMED_DELAY_HOURS = 6


def load_run(directory, run_time):

    path = directory / "response.json"
    raw = path.read_bytes()

    expected_hash = (
        directory / "sha256.txt"
    ).read_text().split()[0]

    assert hashlib.sha256(raw).hexdigest() == expected_hash

    data = json.loads(raw)

    assert not data.get("error", False)
    assert data["utc_offset_seconds"] == 0

    hourly = data["hourly"]

    assert set(hourly) == {"time", *VARIABLES}

    times = hourly["time"]

    assert len(times) == 72

    for variable, unit in VARIABLES.items():

        assert data["hourly_units"][variable] == unit
        assert len(hourly[variable]) == len(times)

    acquired_at = datetime.fromisoformat(
        (directory / "acquired-at-utc.txt")
        .read_text().strip().replace("Z", "+00:00")
    )

    assumed_available_at = (
        run_time + timedelta(hours=ASSUMED_DELAY_HOURS)
    )

    rows = []

    for index, timestamp in enumerate(times):

        valid_time = datetime.fromisoformat(
            timestamp
        ).replace(tzinfo=timezone.utc)

        assert valid_time == (
            run_time + timedelta(hours=index)
        )

        values = []

        for variable in VARIABLES:

            value = hourly[variable][index]

            if value is None:

                assert (
                    variable == "precipitation"
                    and index == 0
                ), (variable, timestamp)

            else:

                assert isinstance(value, (int, float))
                assert not isinstance(value, bool)
                assert math.isfinite(value)

            values.append(value)

        rows.append((
            run_time,
            valid_time,
            index,
            assumed_available_at,
            acquired_at,
            data["latitude"],
            data["longitude"],
            *values
        ))

    print(
        f"{directory.name}: "
        f"{len(rows)} records, "
        "checksum and structural validation PASS"
    )

    return rows


def main():

    connection = duckdb.connect(":memory:")
    connection.execute("SET TimeZone = 'UTC'")

    weather_columns = ", ".join(
        f"{variable} DOUBLE"
        for variable in VARIABLES
    )

    connection.execute(f"""
        CREATE TABLE forecasts (
            model_run_time_utc TIMESTAMPTZ,
            valid_time_utc TIMESTAMPTZ,
            forecast_lead_hours INTEGER,
            assumed_available_at_utc TIMESTAMPTZ,
            acquired_at_utc TIMESTAMPTZ,
            grid_latitude DOUBLE,
            grid_longitude DOUBLE,
            {weather_columns},

            PRIMARY KEY (
                model_run_time_utc,
                valid_time_utc
            )
        )
    """)

    print("=== 1. Individual forecast validation ===")

    rows = []

    for directory, run_time in RUNS.items():

        rows.extend(
            load_run(RUN_ROOT / directory, run_time)
        )

    placeholders = ", ".join(
        "?" for _ in range(7 + len(VARIABLES))
    )

    connection.executemany(
        f"INSERT INTO forecasts VALUES ({placeholders})",
        rows
    )

    print("\n=== 2. Forecast run accounting ===")

    connection.sql("""
        SELECT
            model_run_time_utc,
            COUNT(*) AS records,
            MIN(forecast_lead_hours) AS min_lead,
            MAX(forecast_lead_hours) AS max_lead,
            MIN(valid_time_utc) AS first_valid_time,
            MAX(valid_time_utc) AS last_valid_time
        FROM forecasts
        GROUP BY 1
        ORDER BY 1
    """).show(max_width=220)

    print("\n=== 3. Combined key accounting ===")

    total, distinct_runs, distinct_times = connection.sql("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT model_run_time_utc),
            COUNT(DISTINCT valid_time_utc)
        FROM forecasts
    """).fetchall()[0]

    print("Total forecast rows:", total)
    print("Distinct model runs:", distinct_runs)
    print("Distinct valid timestamps:", distinct_times)

    assert total == 144
    assert distinct_runs == 2
    assert distinct_times == 84

    print("Composite key accounting: PASS")

    print("\n=== 4. Spatial consistency ===")

    connection.sql("""
        SELECT DISTINCT
            model_run_time_utc,
            grid_latitude,
            grid_longitude
        FROM forecasts
        ORDER BY 1
    """).show(max_width=180)

    connection.execute("""
        CREATE VIEW overlapping AS
        SELECT
            a.valid_time_utc,

            a.forecast_lead_hours AS old_lead,
            b.forecast_lead_hours AS new_lead,

            a.temperature_2m AS old_temperature,
            b.temperature_2m AS new_temperature,

            a.wind_speed_10m AS old_wind_speed,
            b.wind_speed_10m AS new_wind_speed,

            a.precipitation AS old_precipitation,
            b.precipitation AS new_precipitation

        FROM forecasts a
        JOIN forecasts b
            ON a.valid_time_utc = b.valid_time_utc

        WHERE a.model_run_time_utc =
            TIMESTAMPTZ '2025-11-01 00:00:00+00'

        AND b.model_run_time_utc =
            TIMESTAMPTZ '2025-11-01 12:00:00+00'
    """)

    print("\n=== 5. Overlapping forecast coverage ===")

    overlap_count = connection.sql("""
        SELECT COUNT(*) FROM overlapping
    """).fetchall()[0][0]

    print("Overlapping valid timestamps:", overlap_count)

    assert overlap_count == 60

    print("Overlap accounting: PASS")

    print("\n=== 6. Forecast differences ===")

    connection.sql("""
        SELECT
            COUNT(*) AS overlapping_hours,

            COUNT(*) FILTER (
                WHERE old_temperature
                    IS DISTINCT FROM new_temperature
            ) AS temperature_changed,

            ROUND(AVG(ABS(
                new_temperature - old_temperature
            )), 3) AS mean_abs_temperature_difference,

            ROUND(MAX(ABS(
                new_temperature - old_temperature
            )), 3) AS max_abs_temperature_difference,

            ROUND(AVG(ABS(
                new_wind_speed - old_wind_speed
            )), 3) AS mean_abs_wind_difference,

            COUNT(
                new_precipitation - old_precipitation
            ) AS comparable_precipitation_hours,

            ROUND(AVG(ABS(
                new_precipitation - old_precipitation
            )), 3) AS mean_abs_precipitation_difference

        FROM overlapping
    """).show(max_width=240)

    print("\n=== 7. Selected overlapping predictions ===")

    connection.sql("""
        SELECT *
        FROM overlapping
        WHERE valid_time_utc IN (
            TIMESTAMPTZ '2025-11-02 00:00:00+00',
            TIMESTAMPTZ '2025-11-02 06:00:00+00',
            TIMESTAMPTZ '2025-11-02 12:00:00+00',
            TIMESTAMPTZ '2025-11-03 00:00:00+00'
        )
        ORDER BY valid_time_utc
    """).show(max_width=240)

    print("\n=== 8. Simulated point-in-time selection ===")

    print(
        "Assumed publication delay:",
        ASSUMED_DELAY_HOURS,
        "hours"
    )

    connection.execute("""
        CREATE TABLE issuance_examples (
            issued_at_utc TIMESTAMPTZ
        )
    """)

    connection.execute("""
        INSERT INTO issuance_examples VALUES
            ('2025-11-01 05:00:00+00'),
            ('2025-11-01 08:00:00+00'),
            ('2025-11-01 14:00:00+00'),
            ('2025-11-01 17:00:00+00'),
            ('2025-11-01 19:00:00+00')
    """)

    connection.execute("""
        CREATE TABLE selected_forecasts AS

        SELECT
            i.issued_at_utc,

            i.issued_at_utc + INTERVAL '24 hours'
                AS target_time_utc,

            f.model_run_time_utc,
            f.assumed_available_at_utc,
            f.forecast_lead_hours,
            f.temperature_2m,
            f.wind_speed_10m

        FROM issuance_examples i

        LEFT JOIN LATERAL (
            SELECT *
            FROM forecasts f

            WHERE f.valid_time_utc =
                i.issued_at_utc + INTERVAL '24 hours'

            AND f.assumed_available_at_utc
                <= i.issued_at_utc

            ORDER BY f.model_run_time_utc DESC
            LIMIT 1
        ) f ON TRUE
    """)

    connection.sql("""
        SELECT *
        FROM selected_forecasts
        ORDER BY issued_at_utc
    """).show(max_width=240)

    print("\n=== 9. Selection validation ===")

    selected, unavailable, violations = connection.sql("""
        SELECT
            COUNT(model_run_time_utc),

            COUNT(*) FILTER (
                WHERE model_run_time_utc IS NULL
            ),

            COUNT(*) FILTER (
                WHERE assumed_available_at_utc
                    > issued_at_utc
            )

        FROM selected_forecasts
    """).fetchall()[0]

    print("Selected forecasts:", selected)
    print("Unavailable forecasts:", unavailable)
    print("Assumed availability violations:", violations)

    assert selected == 4
    assert unavailable == 1
    assert violations == 0

    print("Simulated selection validation: PASS")

    print("\n=== 10. Final summary ===")

    print(json.dumps({
        "forecast_runs": distinct_runs,
        "forecast_records": total,
        "distinct_valid_timestamps": distinct_times,
        "overlapping_valid_timestamps": overlap_count,
        "composite_key_validated": True,
        "assumed_publication_delay_hours":
            ASSUMED_DELAY_HOURS,
        "simulated_selection_passed": True,
        "actual_historical_availability_verified": False,
        "operational_forecast_provenance_verified": False,
        "training_dataset_created": False,
        "forecast_readiness_established": False
    }, indent=2))

    connection.close()

    print(
        "\nWEATHER FORECAST RUN RECONCILIATION COMPLETE"
    )


if __name__ == "__main__":
    main()
