"""Repeat an existing EEA request and reconcile its observations."""

import hashlib
import json

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

import duckdb

from profile_eea import run_query

from reconcile_eea_e2a_snapshots import (
    load_snapshot,
    compare_snapshots,
    OLIVAIS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

E2A_ROOT = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a"
)

PREVIOUS_SNAPSHOT = (
    E2A_ROOT
    / "boundary-probes"
    / "20261208T102652668126Z"
    / "test_b_next_midnight"
)

API_URL = (
    "https://eeadmz1-downloads-api-appservice"
    ".azurewebsites.net/ParquetFile"
)


def main():

    print("=== Repeated E2a acquisition ===")

    # 1. Load and verify the previous acquisition.

    previous_response = (
        PREVIOUS_SNAPSHOT / "response.bin"
    ).read_bytes()

    previous_metadata = json.loads(
        (PREVIOUS_SNAPSHOT / "response-metadata.json")
        .read_text(encoding="utf-8")
    )

    assert (
        hashlib.sha256(previous_response).hexdigest()
        == previous_metadata["sha256"]
    )

    print("Previous response integrity: PASS")

    payload = json.loads(
        (PREVIOUS_SNAPSHOT / "request.json")
        .read_text(encoding="utf-8")
    )

    print("\n=== Original request parameters ===")
    print(json.dumps(payload, indent=2))

    # 2. Create an immutable acquisition directory.

    started = datetime.now(timezone.utc)

    run_id = started.strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    run_directory = (
        E2A_ROOT
        / "repeated-acquisitions"
        / run_id
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=False
    )

    (run_directory / "request.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8"
    )

    # 3. Repeat the same API request.

    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urlopen(request, timeout=120) as response:

        status = response.status
        headers = dict(response.headers.items())
        content = response.read()

    completed = datetime.now(timezone.utc)

    (run_directory / "response.bin").write_bytes(
        content
    )

    metadata = {
        "api_url": API_URL,
        "http_status": status,
        "started_at_utc": started.isoformat(),
        "completed_at_utc": completed.isoformat(),
        "duration_seconds": (
            completed - started
        ).total_seconds(),
        "size_bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "headers": headers,
        "previous_snapshot": str(
            PREVIOUS_SNAPSHOT.relative_to(PROJECT_ROOT)
        )
    }

    (run_directory / "response-metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    print("\n=== Acquisition metadata ===")
    print(json.dumps(metadata, indent=2))

    assert status == 200

    # 4. Verify and extract both archives.

    # Re-extract the previous archive so the comparison
    # uses files derived directly from verified bytes.

    for name, archive_bytes in (
        ("previous-extracted", previous_response),
        ("extracted", content)
    ):

        directory = run_directory / name
        directory.mkdir(exist_ok=False)

        with ZipFile(BytesIO(archive_bytes)) as archive:

            assert archive.testzip() is None

            members = [
                item for item in archive.infolist()
                if not item.is_dir()
                and item.filename.lower().endswith(".parquet")
            ]

            assert members, "No Parquet files returned"

            for index, member in enumerate(members):

                destination = (
                    directory / f"{index:04d}.parquet"
                )

                destination.write_bytes(
                    archive.read(member)
                )

            print(
                f"{name}: ZIP integrity PASS, "
                f"{len(members)} Parquet files"
            )

    # 5. Reuse our existing reconciliation logic.

    with duckdb.connect(":memory:") as connection:

        print("\n=== Snapshot key validation ===")

        old_count = load_snapshot(
            connection,
            "previous",
            run_directory / "previous-extracted"
        )

        new_count = load_snapshot(
            connection,
            "repeated",
            run_directory / "extracted"
        )

        view = compare_snapshots(
            connection,
            "previous",
            "repeated"
        )

        changes = dict(
            connection.sql(f"""
                SELECT change_type, COUNT(*)
                FROM {view}
                GROUP BY change_type
            """).fetchall()
        )

        shared = sum(
            changes.get(category, 0)
            for category in (
                "identical",
                "measurement_fields_changed",
                "reporting_metadata_changed"
            )
        )

        added = changes.get(
            "new_observation", 0
        )

        absent = changes.get(
            "absent_from_new_snapshot", 0
        )

        assert shared + absent == old_count
        assert shared + added == new_count

        print("\nReconciliation accounting: PASS")

        # 6. Distinguish late arrivals from newer hours.

        run_query(
            connection,
            "New observations relative to previous station coverage",
            f"""
            WITH previous_coverage AS (
                SELECT
                    Samplingpoint,
                    MAX("End") AS latest_end
                FROM previous
                GROUP BY Samplingpoint
            )
            SELECT
                CASE
                    WHEN p.Samplingpoint IS NULL
                        THEN 'new_sampling_point'
                    WHEN c.measurement_end <= p.latest_end
                        THEN 'within_previous_station_coverage'
                    ELSE 'after_previous_station_coverage'
                END AS arrival_type,
                COUNT(*) AS records
            FROM {view} c
            LEFT JOIN previous_coverage p
                ON c.sampling_point = p.Samplingpoint
            WHERE c.change_type = 'new_observation'
            GROUP BY arrival_type
            ORDER BY arrival_type
            """
        )

        # 7. Investigate changed measurement fields.

        run_query(
            connection,
            "Measurement revision examples",
            f"""
            SELECT *
            FROM {view}
            WHERE change_type =
                  'measurement_fields_changed'
            ORDER BY sampling_point, measurement_start
            LIMIT 30
            """
        )

        run_query(
            connection,
            "Validity transitions",
            f"""
            SELECT
                old_validity,
                new_validity,
                COUNT(*) AS records
            FROM {view}
            WHERE old_validity
                  IS DISTINCT FROM new_validity
              AND change_type NOT IN (
                  'new_observation',
                  'absent_from_new_snapshot'
              )
            GROUP BY old_validity, new_validity
            ORDER BY old_validity, new_validity
            """
        )

        # 8. Examine yesterday's invalid Olivais hours.

        run_query(
            connection,
            "Previously invalid Olivais observations",
            f"""
            SELECT *
            FROM {view}
            WHERE sampling_point = '{OLIVAIS}'
              AND old_validity = -99
            ORDER BY measurement_start
            """
        )

        run_query(
            connection,
            "Repeated Olivais quality accounting",
            f"""
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records
            FROM repeated
            WHERE Samplingpoint = '{OLIVAIS}'
            GROUP BY Validity, Verification
            ORDER BY Validity, Verification
            """
        )

        run_query(
            connection,
            "Latest 24 Olivais observations",
            f"""
            SELECT
                Start,
                "End",
                Value,
                Validity,
                Verification,
                ResultTime
            FROM repeated
            WHERE Samplingpoint = '{OLIVAIS}'
            ORDER BY Start DESC
            LIMIT 24
            """
        )

        summary = {
            "previous_records": old_count,
            "repeated_records": new_count,
            "shared_keys": shared,
            "new_keys": added,
            "absent_keys": absent,
            "change_categories": changes,
            "accounting_passed": True
        }

        (run_directory / "comparison.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8"
        )

        print("\n=== Comparison summary ===")
        print(json.dumps(summary, indent=2))

    print(f"\nEvidence directory: {run_directory}")

    print("\nE2A REPEATED ACQUISITION COMPLETE")


if __name__ == "__main__":
    main()
