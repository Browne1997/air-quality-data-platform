"""Reconcile overlapping EEA E2a acquisition snapshots."""

import argparse
import hashlib
import json
from pathlib import Path

import duckdb

from profile_eea import run_query


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROBE_ROOT = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a/boundary-probes"
)

OLIVAIS = "PT/SPO-PT03071_06001_100"

KEY_COLUMNS = (
    "Samplingpoint",
    "Pollutant",
    "AggType",
    "Start",
    "End",
)

MEASUREMENT_COLUMNS = (
    "Value",
    "Unit",
    "Validity",
    "Verification",
    "DataCapture",
)

METADATA_COLUMNS = (
    "ResultTime",
    "FkObservationLog",
)


def load_snapshot(connection, name, directory):

    files = sorted(directory.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files in {directory}"
        )

    connection.read_parquet(
        [str(path) for path in files],
        union_by_name=True
    ).create_view(name)

    key_sql = ", ".join(
        f'"{column}"' for column in KEY_COLUMNS
    )

    null_sql = " OR ".join(
        f'"{column}" IS NULL'
        for column in KEY_COLUMNS
    )

    null_keys = connection.sql(f"""
        SELECT COUNT(*)
        FROM {name}
        WHERE {null_sql}
    """).fetchall()[0][0]

    assert null_keys == 0, (
        f"{name}: null observation keys"
    )

    duplicate_groups = connection.sql(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_sql}
            FROM {name}
            GROUP BY {key_sql}
            HAVING COUNT(*) > 1
        )
    """).fetchall()[0][0]

    assert duplicate_groups == 0, (
        f"{name}: duplicate observation keys"
    )

    count = connection.sql(
        f"SELECT COUNT(*) FROM {name}"
    ).fetchall()[0][0]

    print(
        f"{name}: {count} records, "
        f"{len(files)} files, key validation PASS"
    )

    return count


def compare_snapshots(connection, old, new):

    join_sql = " AND ".join(
        f'o."{column}" = n."{column}"'
        for column in KEY_COLUMNS
    )

    measurement_changed = " OR ".join(
        f'o."{column}" IS DISTINCT FROM n."{column}"'
        for column in MEASUREMENT_COLUMNS
    )

    metadata_changed = " OR ".join(
        f'o."{column}" IS DISTINCT FROM n."{column}"'
        for column in METADATA_COLUMNS
    )

    view = f"{old}_vs_{new}"

    connection.sql(f"""
        CREATE VIEW {view} AS
        SELECT
            COALESCE(
                o.Samplingpoint,
                n.Samplingpoint
            ) AS sampling_point,

            COALESCE(o.Start, n.Start)
                AS measurement_start,

            COALESCE(o."End", n."End")
                AS measurement_end,

            o.Value AS old_value,
            n.Value AS new_value,

            o.Validity AS old_validity,
            n.Validity AS new_validity,

            o.Verification AS old_verification,
            n.Verification AS new_verification,

            o.ResultTime AS old_result_time,
            n.ResultTime AS new_result_time,

            CASE
                WHEN o.Samplingpoint IS NULL
                    THEN 'new_observation'

                WHEN n.Samplingpoint IS NULL
                    THEN 'absent_from_new_snapshot'

                WHEN {measurement_changed}
                    THEN 'measurement_fields_changed'

                WHEN {metadata_changed}
                    THEN 'reporting_metadata_changed'

                ELSE 'identical'
            END AS change_type

        FROM {old} o
        FULL OUTER JOIN {new} n
            ON {join_sql}
    """)

    run_query(
        connection,
        f"{old} versus {new}",
        f"""
        SELECT
            change_type,
            COUNT(*) AS records
        FROM {view}
        GROUP BY change_type
        ORDER BY change_type
        """
    )

    run_query(
        connection,
        f"{old} versus {new}: Olivais",
        f"""
        SELECT
            change_type,
            COUNT(*) AS records
        FROM {view}
        WHERE sampling_point = '{OLIVAIS}'
        GROUP BY change_type
        ORDER BY change_type
        """
    )

    return view


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "run_id",
        help="Existing boundary probe run directory name"
    )

    args = parser.parse_args()

    run_directory = PROBE_ROOT / args.run_id

    if not run_directory.is_dir():
        raise FileNotFoundError(run_directory)

    print("=== E2a snapshot reconciliation ===")
    print(f"Evidence directory: {run_directory}")

    # Verify both additional response archives.

    for name in (
        "test_a_midnight",
        "test_b_next_midnight"
    ):

        directory = run_directory / name

        metadata = json.loads(
            (directory / "response-metadata.json")
            .read_text(encoding="utf-8")
        )

        response = (
            directory / "response.bin"
        ).read_bytes()

        assert len(response) == metadata["size_bytes"]

        assert (
            hashlib.sha256(response).hexdigest()
            == metadata["sha256"]
        )

        print(f"{name} response integrity: PASS")

    with duckdb.connect(":memory:") as connection:

        print("\n=== 1. Snapshot key validation ===")

        counts = {
            "original": load_snapshot(
                connection,
                "original",
                run_directory / "original-extracted"
            ),
            "test_a": load_snapshot(
                connection,
                "test_a",
                run_directory
                / "test_a_midnight/extracted"
            ),
            "test_b": load_snapshot(
                connection,
                "test_b",
                run_directory
                / "test_b_next_midnight/extracted"
            )
        }

        print("\n=== 2. Original versus Test A ===")

        compare_snapshots(
            connection,
            "original",
            "test_a"
        )

        print("\n=== 3. Test A versus Test B ===")

        view = compare_snapshots(
            connection,
            "test_a",
            "test_b"
        )

        print("\n=== 4. Reconciliation accounting ===")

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

        assert shared + absent == counts["test_a"]
        assert shared + added == counts["test_b"]

        print(f"Shared observation keys: {shared}")
        print(f"New observation keys: {added}")
        print(f"Absent observation keys: {absent}")

        print("Snapshot reconciliation accounting: PASS")

        run_query(
            connection,
            "5. New observations by sampling point",
            f"""
            SELECT
                sampling_point,
                COUNT(*) AS new_records,
                MIN(measurement_start) AS earliest_start,
                MAX(measurement_end) AS latest_end
            FROM {view}
            WHERE change_type = 'new_observation'
            GROUP BY sampling_point
            ORDER BY new_records DESC, sampling_point
            """
        )

        run_query(
            connection,
            "6. Changed measurement examples",
            f"""
            SELECT *
            FROM {view}
            WHERE change_type =
                  'measurement_fields_changed'
            ORDER BY sampling_point, measurement_start
            LIMIT 20
            """
        )

        run_query(
            connection,
            "7. Latest 12 Olivais observations",
            f"""
            SELECT
                Start,
                "End",
                Value,
                Validity,
                Verification,
                ResultTime
            FROM test_b
            WHERE Samplingpoint = '{OLIVAIS}'
            ORDER BY Start DESC
            LIMIT 12
            """
        )

        run_query(
            connection,
            "8. Olivais quality accounting",
            f"""
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records
            FROM test_b
            WHERE Samplingpoint = '{OLIVAIS}'
            GROUP BY Validity, Verification
            ORDER BY Validity, Verification
            """
        )

        run_query(
            connection,
            "9. Olivais latest eligible feature window",
            f"""
            WITH eligible AS (
                SELECT *
                FROM test_b
                WHERE Samplingpoint = '{OLIVAIS}'
                  AND AggType = 'hour'
                  AND Validity IN (1, 2, 3)
                  AND Verification IN (1, 2, 3)
                  AND Value IS NOT NULL
                  AND isfinite(CAST(Value AS DOUBLE))
            ),
            boundary AS (
                SELECT MAX("End") AS latest_valid_end
                FROM eligible
            )
            SELECT
                b.latest_valid_end,
                COUNT(e.Start) AS eligible_hours,
                COUNT(DISTINCT e.Start)
                    AS distinct_eligible_hours,
                24 AS expected_hours
            FROM boundary b
            LEFT JOIN eligible e
                ON e.Start >=
                   b.latest_valid_end - INTERVAL '24 hours'
               AND e."End" <= b.latest_valid_end
            GROUP BY b.latest_valid_end
            """
        )

    print("\nE2A SNAPSHOT RECONCILIATION COMPLETE")


if __name__ == "__main__":
    main()
