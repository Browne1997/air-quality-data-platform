"""Acquire and profile current EEA operational data."""

import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

from profile_eea import run_query

from probe_eea_e2a_boundaries import acquire

from reconcile_eea_e2a_snapshots import (
    load_snapshot,
    OLIVAIS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

E2A_ROOT = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a"
)

SOURCE_TIMEZONE = timezone(timedelta(hours=1))


def main():

    now = datetime.now(timezone.utc)

    # Construct API request boundaries in UTC.
    # This is separate from the timezone convention
    # used by the returned measurement timestamps.

    request_midnight_utc = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    start = request_midnight_utc - timedelta(days=3)
    end = request_midnight_utc + timedelta(days=1)

    payload = {
        "countries": ["PT"],
        "cities": [],
        "pollutants": [
            "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/6001"
        ],
        "dataset": 1,
        "dateTimeStart": start.isoformat(),
        "dateTimeEnd": end.isoformat(),
        "aggregationType": "hour",
        "compress": True
    }

    run_id = now.strftime("%Y%m%dT%H%M%S%fZ")

    directory = (
        E2A_ROOT
        / "freshness-probes"
        / run_id
    )

    directory.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=== Current E2a freshness acquisition ===")
    print(json.dumps(payload, indent=2))

    acquire(payload, directory)

    # Reuse the saved acquisition metadata.

    metadata = json.loads(
        (directory / "response-metadata.json")
        .read_text(encoding="utf-8")
    )

    acquired = datetime.fromisoformat(
        metadata["completed_at_utc"]
    )

    # Extract the archive if acquire() has not
    # already created the extracted directory.

    extracted = directory / "extracted"

    if not extracted.exists():

        from zipfile import ZipFile

        extracted.mkdir()

        with ZipFile(directory / "response.bin") as archive:

            assert archive.testzip() is None

            members = [
                item for item in archive.infolist()
                if not item.is_dir()
                and item.filename.lower().endswith(".parquet")
            ]

            assert members, "No Parquet files returned"

            for index, member in enumerate(members):

                destination = (
                    extracted / f"{index:04d}.parquet"
                )

                destination.write_bytes(
                    archive.read(member)
                )

    with duckdb.connect(":memory:") as connection:

        total_records = load_snapshot(
            connection,
            "observations",
            extracted
        )

        # Convert acquisition time into the original
        # source timestamp convention for comparison.

        source_cutoff = acquired.astimezone(
            SOURCE_TIMEZONE
        ).replace(tzinfo=None)

        connection.execute("""
            CREATE TABLE olivais AS
            SELECT *
            FROM observations
            WHERE Samplingpoint = ?
              AND Pollutant = 6001
              AND AggType = 'hour'
              AND "End" <= ?
        """, [OLIVAIS, source_cutoff])

        connection.sql("""
            CREATE VIEW eligible AS
            SELECT *
            FROM olivais
            WHERE Validity IN (1, 2, 3)
              AND Verification IN (1, 2, 3)
              AND Value IS NOT NULL
              AND isfinite(CAST(Value AS DOUBLE))
              AND "End" = Start + INTERVAL '1 hour'
              AND Start = date_trunc('hour', Start)
        """)

        run_query(
            connection,
            "1. Nationwide acquisition coverage",
            """
            SELECT
                COUNT(*) AS records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points,
                MIN(Start) AS earliest_start,
                MAX("End") AS latest_end
            FROM observations
            """
        )

        run_query(
            connection,
            "2. Olivais quality accounting",
            """
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records
            FROM olivais
            GROUP BY Validity, Verification
            ORDER BY Validity, Verification
            """
        )

        latest, latest_eligible = connection.sql("""
            SELECT
                (SELECT MAX("End") FROM olivais),
                (SELECT MAX("End") FROM eligible)
        """).fetchall()[0]

        assert latest is not None, (
            "No completed Olivais observations"
        )

        assert latest_eligible is not None, (
            "No eligible Olivais observations"
        )

        latest_utc = latest.replace(
            tzinfo=SOURCE_TIMEZONE
        ).astimezone(timezone.utc)

        eligible_utc = latest_eligible.replace(
            tzinfo=SOURCE_TIMEZONE
        ).astimezone(timezone.utc)

        measurement_age = (
            acquired - latest_utc
        ).total_seconds() / 3600

        eligible_age = (
            acquired - eligible_utc
        ).total_seconds() / 3600

        print("\n=== 3. Current freshness ===")
        print(f"Acquired UTC: {acquired}")
        print(f"Latest measurement UTC: {latest_utc}")
        print(f"Latest eligible UTC: {eligible_utc}")
        print(f"Measurement age: {measurement_age:.2f} hours")
        print(f"Eligible age: {eligible_age:.2f} hours")

        # Validate every expected hourly interval
        # in the latest eligible 24-hour window.

        connection.execute("""
            CREATE TABLE expected_hours AS
            SELECT
                hour_start,
                hour_start + INTERVAL '1 hour'
                    AS hour_end
            FROM generate_series(
                CAST(? AS TIMESTAMP) - INTERVAL '24 hours',
                CAST(? AS TIMESTAMP) - INTERVAL '1 hour',
                INTERVAL '1 hour'
            ) AS hours(hour_start)
        """, [latest_eligible, latest_eligible])

        connection.sql("""
            CREATE VIEW feature_window AS
            SELECT
                h.hour_start,
                h.hour_end,
                COUNT(e.Start) AS eligible_records
            FROM expected_hours h
            LEFT JOIN eligible e
                ON e.Start = h.hour_start
               AND e."End" = h.hour_end
            GROUP BY h.hour_start, h.hour_end
        """)

        run_query(
            connection,
            "4. Latest eligible 24-hour window",
            """
            SELECT
                COUNT(*) AS expected_hours,
                COUNT(*) FILTER (
                    WHERE eligible_records = 1
                ) AS complete_hours,
                COUNT(*) FILTER (
                    WHERE eligible_records = 0
                ) AS missing_eligible_hours,
                COUNT(*) FILTER (
                    WHERE eligible_records > 1
                ) AS duplicate_hours
            FROM feature_window
            """
        )

        run_query(
            connection,
            "5. Missing or ambiguous feature intervals",
            """
            SELECT *
            FROM feature_window
            WHERE eligible_records <> 1
            ORDER BY hour_start
            """
        )

        run_query(
            connection,
            "6. Latest 24 Olivais observations",
            """
            SELECT
                Start,
                "End",
                Value,
                Validity,
                Verification,
                ResultTime
            FROM olivais
            ORDER BY Start DESC
            LIMIT 24
            """
        )

        expected, complete, missing, duplicates = (
            connection.sql("""
                SELECT
                    COUNT(*),
                    COUNT(*) FILTER (
                        WHERE eligible_records = 1
                    ),
                    COUNT(*) FILTER (
                        WHERE eligible_records = 0
                    ),
                    COUNT(*) FILTER (
                        WHERE eligible_records > 1
                    )
                FROM feature_window
            """).fetchall()[0]
        )

        assert expected == 24

        summary = {
            "acquired_at_utc": acquired.isoformat(),
            "source_timezone": "UTC+01:00",
            "total_records": total_records,
            "latest_measurement_end_utc":
                latest_utc.isoformat(),
            "latest_eligible_end_utc":
                eligible_utc.isoformat(),
            "measurement_age_hours":
                round(measurement_age, 4),
            "eligible_age_hours":
                round(eligible_age, 4),
            "expected_feature_hours": expected,
            "complete_feature_hours": complete,
            "missing_eligible_hours": missing,
            "duplicate_hours": duplicates,
            "feature_window_complete":
                complete == expected,
            "quality_policy": "provisional",
            "forecast_readiness_established": False
        }

        (directory / "freshness-summary.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8"
        )

        print("\n=== Freshness summary ===")
        print(json.dumps(summary, indent=2))

    print(f"\nEvidence directory: {directory}")
    print("\nE2A CURRENT FRESHNESS PROFILE COMPLETE")


if __name__ == "__main__":
    main()
