import argparse
import hashlib
import json

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

METADATA_ROOT = (
    PROJECT_ROOT
    / "data/exploration/open-meteo/model-metadata"
)


def utc_timestamp(value):

    assert isinstance(value, int)
    assert not isinstance(value, bool)

    return datetime.fromtimestamp(
        value, tz=timezone.utc
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--acquisition-id",
        required=True
    )

    args = parser.parse_args()

    directory = (
        METADATA_ROOT / args.acquisition_id
    )

    raw = (directory / "response.json").read_bytes()

    expected_hash = (
        directory / "sha256.txt"
    ).read_text().split()[0]

    actual_hash = hashlib.sha256(raw).hexdigest()

    assert actual_hash == expected_hash

    data = json.loads(raw)

    required_fields = {
        "last_run_initialisation_time",
        "last_run_modification_time",
        "last_run_availability_time",
        "data_end_time",
        "temporal_resolution_seconds",
        "update_interval_seconds",
        "crs_wkt"
    }

    assert required_fields.issubset(data)

    acquired_at = datetime.fromisoformat(
        (directory / "acquired-at-utc.txt")
        .read_text().strip().replace("Z", "+00:00")
    )

    initialised = utc_timestamp(
        data["last_run_initialisation_time"]
    )

    modified = utc_timestamp(
        data["last_run_modification_time"]
    )

    available = utc_timestamp(
        data["last_run_availability_time"]
    )

    data_end = utc_timestamp(
        data["data_end_time"]
    )

    resolution = data["temporal_resolution_seconds"]
    update_interval = data["update_interval_seconds"]

    assert resolution > 0
    assert update_interval > 0
    assert initialised <= available
    assert initialised <= modified
    assert available <= acquired_at
    assert data_end > initialised

    availability_delay = (
        available - initialised
    ).total_seconds()

    print("=== 1. Acquisition integrity ===")
    print("Acquisition ID:", args.acquisition_id)
    print("Acquired at:", acquired_at)
    print("Response bytes:", len(raw))
    print("SHA-256:", actual_hash)
    print("Checksum verification: PASS")

    print("\n=== 2. Model metadata ===")
    print("Model initialised:", initialised)
    print("Model modified:", modified)
    print("Model available:", available)
    print("Reported data end:", data_end)
    print("Temporal resolution seconds:", resolution)
    print("Update interval seconds:", update_interval)

    print("\n=== 3. Availability diagnostics ===")

    print(
        "Availability delay seconds:",
        availability_delay
    )

    print(
        "Availability delay hours:",
        round(availability_delay / 3600, 4)
    )

    print(
        "Model age at acquisition hours:",
        round(
            (acquired_at - initialised)
            .total_seconds() / 3600,
            4
        )
    )

    print(
        "Time since reported availability hours:",
        round(
            (acquired_at - available)
            .total_seconds() / 3600,
            4
        )
    )

    print("\n=== 4. Grid definition ===")
    print(data["crs_wkt"])

    print("\n=== 5. Candidate Single Runs request ===")

    run_parameter = initialised.strftime(
        "%Y-%m-%dT%H:%M"
    )

    print("Model: ecmwf_ifs")
    print("Run parameter:", run_parameter)

    print("\n=== 6. Final summary ===")

    print(json.dumps({
        "weather_model": "ecmwf_ifs",
        "acquisition_id": args.acquisition_id,
        "acquired_at_utc": acquired_at.isoformat(),
        "sha256": actual_hash,
        "model_run_time_utc": initialised.isoformat(),
        "reported_modification_time_utc":
            modified.isoformat(),
        "reported_availability_time_utc":
            available.isoformat(),
        "reported_data_end_time_utc":
            data_end.isoformat(),
        "availability_delay_seconds":
            availability_delay,
        "temporal_resolution_seconds":
            resolution,
        "update_interval_seconds":
            update_interval,
        "candidate_single_run_parameter":
            run_parameter,
        "metadata_validation_passed": True,
        "single_run_availability_verified": False,
        "historical_availability_verified": False,
        "forecast_readiness_established": False
    }, indent=2))

    print("\nWEATHER MODEL METADATA PROFILE COMPLETE")


if __name__ == "__main__":
    main()
