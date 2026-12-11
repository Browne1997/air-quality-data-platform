import argparse
import hashlib
import json
import math

from datetime import datetime, timedelta, timezone
from pathlib import Path

from profile_open_meteo import VARIABLES


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OPERATIONAL_ROOT = (
    PROJECT_ROOT
    / "data/exploration/open-meteo/operational"
)

ARCHIVED_REFERENCE = (
    PROJECT_ROOT
    / "data/exploration/open-meteo/single-runs"
    / "20251101T0000Z/response.json"
)


def parse_utc(value):

    timestamp = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(
            tzinfo=timezone.utc
        )

    return timestamp.astimezone(timezone.utc)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--acquisition-id",
        required=True
    )

    args = parser.parse_args()

    directory = (
        OPERATIONAL_ROOT / args.acquisition_id
    )

    path = directory / "response.json"

    raw = path.read_bytes()

    expected_hash = (
        directory / "sha256.txt"
    ).read_text().split()[0]

    actual_hash = hashlib.sha256(raw).hexdigest()

    assert actual_hash == expected_hash

    print("=== 1. Acquisition integrity ===")
    print("Evidence directory:", directory)
    print("Response bytes:", len(raw))
    print("SHA-256:", actual_hash)
    print("Checksum verification: PASS")

    data = json.loads(raw)

    assert not data.get("error", False)
    assert data["utc_offset_seconds"] == 0

    acquired_at = parse_utc(
        (directory / "acquired-at-utc.txt")
        .read_text().strip()
    )

    request_started = parse_utc(
        (directory / "request-started-at-utc.txt")
        .read_text().strip()
    )

    assert acquired_at >= request_started

    print("\n=== 2. Acquisition timing ===")
    print("Request started:", request_started)
    print("Acquired at:", acquired_at)
    print(
        "Recorded duration seconds:",
        (acquired_at - request_started)
        .total_seconds()
    )

    print("\n=== 3. Response metadata ===")

    print(json.dumps({
        key: value
        for key, value in data.items()
        if key not in ("hourly", "hourly_units")
    }, indent=2))

    hourly = data["hourly"]

    assert set(hourly) == {"time", *VARIABLES}

    times = [
        parse_utc(value)
        for value in hourly["time"]
    ]

    assert len(times) == 72
    assert len(times) == len(set(times))

    print("\n=== 4. Schema and unit validation ===")

    for variable, expected_unit in VARIABLES.items():

        assert (
            data["hourly_units"][variable]
            == expected_unit
        )

        assert len(hourly[variable]) == len(times)

        print(
            f"{variable}: "
            f"{expected_unit}, "
            f"{len(hourly[variable])} records"
        )

    print("Schema and units: PASS")

    print("\n=== 5. Temporal coverage ===")

    unexpected_steps = sum(
        current - previous != timedelta(hours=1)
        for previous, current in zip(
            times, times[1:]
        )
    )

    assert unexpected_steps == 0

    future_hours = sum(
        value >= acquired_at
        for value in times
    )

    print("First valid time:", times[0])
    print("Last valid time:", times[-1])
    print("Records:", len(times))
    print("Distinct timestamps:", len(set(times)))
    print("Unexpected timestamp steps:", unexpected_steps)
    print("Future valid timestamps:", future_hours)

    print(
        "Remaining forecast coverage hours:",
        round(
            (times[-1] - acquired_at)
            .total_seconds() / 3600,
            3
        )
    )

    print("Temporal continuity: PASS")

    print("\n=== 6. Numeric quality ===")

    null_counts = {}
    nonfinite_counts = {}

    for variable in VARIABLES:

        values = hourly[variable]

        null_counts[variable] = sum(
            value is None
            for value in values
        )

        nonfinite_counts[variable] = sum(
            value is not None
            and (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
            )
            for value in values
        )

        print(
            f"{variable}: "
            f"nulls={null_counts[variable]}, "
            f"invalid_numeric="
            f"{nonfinite_counts[variable]}"
        )

    assert sum(nonfinite_counts.values()) == 0

    print("\n=== 7. Physical range checks ===")

    range_rules = {
        "relative_humidity_2m":
            lambda value: 0 <= value <= 100,
        "precipitation":
            lambda value: value >= 0,
        "surface_pressure":
            lambda value: value > 0,
        "wind_speed_10m":
            lambda value: value >= 0,
        "wind_direction_10m":
            lambda value: 0 <= value <= 360,
        "cloud_cover":
            lambda value: 0 <= value <= 100,
    }

    range_violations = {}

    for variable, rule in range_rules.items():

        range_violations[variable] = sum(
            value is not None and not rule(value)
            for value in hourly[variable]
        )

        print(
            f"{variable}: "
            f"{range_violations[variable]} violations"
        )

    assert sum(range_violations.values()) == 0

    print("Physical range checks: PASS")

    print("\n=== 8. Archived forecast spatial comparison ===")

    archived = json.loads(
        ARCHIVED_REFERENCE.read_text()
    )

    same_grid = (
        data["latitude"] == archived["latitude"]
        and data["longitude"] == archived["longitude"]
    )

    print(
        "Archived coordinates:",
        archived["latitude"],
        archived["longitude"]
    )

    print(
        "Operational coordinates:",
        data["latitude"],
        data["longitude"]
    )

    print("Same returned grid coordinates:", same_grid)

    print("\n=== 9. Proposed 24-hour forecast coverage ===")

    # Use the next whole UTC hour at or after
    # acquisition as an illustrative issuance time.
    issuance_time = acquired_at.replace(
        minute=0,
        second=0,
        microsecond=0
    )

    if issuance_time < acquired_at:
        issuance_time += timedelta(hours=1)

    target_time = issuance_time + timedelta(hours=24)

    # Weather valid times representing the next
    # 24 hourly endpoints after issuance.
    required_times = [
        issuance_time + timedelta(hours=offset)
        for offset in range(1, 25)
    ]

    time_index = {
        value: index
        for index, value in enumerate(times)
    }

    complete_hours = 0
    missing_hours = []
    incomplete_hours = []

    for valid_time in required_times:

        index = time_index.get(valid_time)

        if index is None:

            missing_hours.append(
                valid_time.isoformat()
            )

            continue

        missing_variables = [
            variable
            for variable in VARIABLES
            if hourly[variable][index] is None
        ]

        if missing_variables:

            incomplete_hours.append({
                "valid_time_utc":
                    valid_time.isoformat(),
                "missing_variables":
                    missing_variables
            })

        else:
            complete_hours += 1

    print("Illustrative issuance:", issuance_time)
    print("PM2.5 target time:", target_time)
    print("Expected weather hours:", len(required_times))
    print("Complete weather hours:", complete_hours)
    print("Missing timestamps:", missing_hours)
    print("Incomplete hours:", incomplete_hours)

    window_complete = complete_hours == 24

    print("Weather window complete:", window_complete)

    print("\n=== 10. Weather at the target timestamp ===")

    target_index = time_index.get(target_time)

    if target_index is not None:

        print(json.dumps({
            "valid_time_utc":
                target_time.isoformat(),
            **{
                variable:
                    hourly[variable][target_index]
                for variable in VARIABLES
            }
        }, indent=2))

    else:
        print("Target timestamp unavailable")

    print("\n=== 11. Forecast run identity ===")

    identity_fields = {
        key: value
        for key, value in data.items()
        if "run" in key.lower()
        or "initialisation" in key.lower()
        or "initialization" in key.lower()
    }

    print(json.dumps(identity_fields, indent=2))

    print(
        "Explicit run-related fields present:",
        bool(identity_fields)
    )

    print("\n=== 12. Final summary ===")

    summary = {
        "weather_model_requested": "ecmwf_ifs",
        "acquisition_id": args.acquisition_id,
        "acquired_at_utc": acquired_at.isoformat(),
        "response_bytes": len(raw),
        "sha256": actual_hash,
        "weather_records": len(times),
        "weather_variables": len(VARIABLES),
        "schema_and_units_passed": True,
        "temporal_continuity_passed": True,
        "physical_range_checks_passed": True,
        "null_counts": null_counts,
        "same_grid_as_archived_reference": same_grid,
        "illustrative_issuance_time_utc":
            issuance_time.isoformat(),
        "target_time_utc":
            target_time.isoformat(),
        "expected_weather_hours": 24,
        "complete_weather_hours": complete_hours,
        "weather_window_complete": window_complete,
        "explicit_run_related_fields_present":
            bool(identity_fields),
        "model_run_identity_verified": False,
        "training_serving_consistency_verified": False,
        "forecast_readiness_established": False
    }

    print(json.dumps(summary, indent=2))

    print(
        "\nOPERATIONAL WEATHER PROFILE COMPLETE"
    )


if __name__ == "__main__":
    main()
