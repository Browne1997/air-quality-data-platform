"""Investigate EEA E2a API date-boundary behaviour."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile, is_zipfile

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

BASE_REQUEST_PATH = (
    PROJECT_ROOT
    / "artifacts/exploration/eea-e2a-request.json"
)

BASE_RESPONSE_PATH = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a/initial-response.bin"
)

PROBE_ROOT = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a/boundary-probes"
)

API_URL = (
    "https://eeadmz1-downloads-api-appservice"
    ".azurewebsites.net/ParquetFile"
)

OLIVAIS = "PT/SPO-PT03071_06001_100"

EXPECTED_BASE_SHA256 = (
    "67a1ca6d27cf8bc4f73e6086ef7d3f8689"
    "bed0ab1b8ab1e268cff5d1bf17f785"
)


def profile_archive(content, directory):

    assert is_zipfile(BytesIO(content)), (
        "Response is not a ZIP archive"
    )

    directory.mkdir(parents=True, exist_ok=False)

    with ZipFile(BytesIO(content)) as archive:

        assert archive.testzip() is None

        members = [
            member
            for member in archive.namelist()
            if member.lower().endswith(".parquet")
        ]

        if not members:
            raise ValueError("No Parquet files returned")

        paths = []

        for index, member in enumerate(members):

            # Generate safe local filenames rather than
            # trusting paths supplied inside the archive.
            path = directory / f"{index:04d}.parquet"
            path.write_bytes(archive.read(member))
            paths.append(str(path))

    with duckdb.connect(":memory:") as connection:

        connection.read_parquet(
            paths,
            union_by_name=True
        ).create_view("observations")

        rows = connection.sql(f"""
            SELECT
                COUNT(*) AS records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points,
                MIN(Start) AS earliest_start,
                MAX("End") AS latest_end,

                COUNT(*) FILTER (
                    WHERE Samplingpoint = '{OLIVAIS}'
                ) AS olivais_records,

                MAX("End") FILTER (
                    WHERE Samplingpoint = '{OLIVAIS}'
                ) AS olivais_latest_end,

                MAX("End") FILTER (
                    WHERE Samplingpoint = '{OLIVAIS}'
                      AND Validity IN (1, 2, 3)
                      AND Value IS NOT NULL
                      AND isfinite(CAST(Value AS DOUBLE))
                ) AS olivais_latest_valid_end

            FROM observations
        """).fetchall()

    keys = [
        "records",
        "sampling_points",
        "earliest_start",
        "latest_end",
        "olivais_records",
        "olivais_latest_end",
        "olivais_latest_valid_end"
    ]

    return dict(zip(keys, rows[0]))


def acquire(payload, directory):

    directory.mkdir(parents=True, exist_ok=False)

    body = json.dumps(payload, indent=2).encode("utf-8")

    (directory / "request.json").write_bytes(body)

    request = Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    started_at = datetime.now(timezone.utc)

    try:
        with urlopen(request, timeout=120) as response:

            content = response.read()
            status = response.status
            headers = dict(response.headers.items())

    except HTTPError as error:

        (directory / "error-response.bin").write_bytes(
            error.read()
        )

        print(f"HTTP error: {error.code}")
        raise

    except URLError as error:

        print(f"Connection error: {error}")
        raise

    completed_at = datetime.now(timezone.utc)

    (directory / "response.bin").write_bytes(content)

    metadata = {
        "http_status": status,
        "started_at_utc": started_at.isoformat(),
        "completed_at_utc": completed_at.isoformat(),
        "duration_seconds": (
            completed_at - started_at
        ).total_seconds(),
        "response_headers": headers,
        "size_bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest()
    }

    (directory / "response-metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n",
        encoding="utf-8"
    )

    print(f"HTTP status: {status}")
    print(f"Response size: {len(content)} bytes")
    print(f"Completed at: {completed_at.isoformat()}")

    return content


def main():

    base_request = json.loads(
        BASE_REQUEST_PATH.read_text(encoding="utf-8")
    )

    original_end = datetime.fromisoformat(
        base_request["dateTimeEnd"]
    )

    assert original_end.tzinfo is not None

    midnight = original_end.astimezone(
        timezone.utc
    ).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    run_directory = PROBE_ROOT / run_id

    run_directory.mkdir(parents=True, exist_ok=False)

    original_content = BASE_RESPONSE_PATH.read_bytes()

    assert (
        hashlib.sha256(original_content).hexdigest()
        == EXPECTED_BASE_SHA256
    )

    print("Original response integrity: PASS")

    results = {}

    print("\n=== Original acquisition ===")

    results["original"] = profile_archive(
        original_content,
        run_directory / "original-extracted"
    )

    print(json.dumps(
        results["original"],
        indent=2,
        default=str
    ))

    tests = {
        "test_a_midnight": midnight,
        "test_b_next_midnight": (
            midnight + timedelta(days=1)
        )
    }

    for name, end in tests.items():

        print(f"\n=== {name} ===")

        payload = dict(base_request)
        payload["dateTimeEnd"] = end.isoformat()

        print(json.dumps(payload, indent=2))

        directory = run_directory / name

        try:
            content = acquire(payload, directory)

            results[name] = profile_archive(
                content,
                directory / "extracted"
            )

        except (HTTPError, URLError, ValueError,
                AssertionError, TimeoutError) as error:

            results[name] = {
                "error": str(error)
            }

        print(json.dumps(
            results[name],
            indent=2,
            default=str
        ))

    output = run_directory / "comparison.json"

    output.write_text(
        json.dumps(results, indent=2, default=str)
        + "\n",
        encoding="utf-8"
    )

    print("\n=== Boundary comparison ===")

    for name, result in results.items():

        print(f"\n{name}")

        for key, value in result.items():
            print(f"  {key}: {value}")

    print(f"\nEvidence directory: {run_directory}")

    assert all(
        "error" not in result
        for result in results.values()
    ), "One or more boundary probes failed"

    print("\nE2A BOUNDARY INVESTIGATION COMPLETE")


if __name__ == "__main__":
    main()
