"""Profile measurement revisions and their temporal distribution."""

from pathlib import Path

import duckdb

from profile_eea import run_query

from reconcile_eea_e2a_snapshots import (
    load_snapshot,
    compare_snapshots,
    KEY_COLUMNS,
    MEASUREMENT_COLUMNS,
    METADATA_COLUMNS,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RUN_DIRECTORY = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a"
    / "repeated-acquisitions"
    / "20261209T144242113721Z"
)


def main():

    with duckdb.connect(":memory:") as connection:

        load_snapshot(
            connection,
            "previous",
            RUN_DIRECTORY / "previous-extracted"
        )

        load_snapshot(
            connection,
            "repeated",
            RUN_DIRECTORY / "extracted"
        )

        view = compare_snapshots(
            connection,
            "previous",
            "repeated"
        )

        # 1. Identify exactly which fields changed.

        join_sql = " AND ".join(
            f'o."{column}" = n."{column}"'
            for column in KEY_COLUMNS
        )

        columns = (
            MEASUREMENT_COLUMNS + METADATA_COLUMNS
        )

        field_queries = [
            f"""
            SELECT
                '{column}' AS field_name,
                COUNT(*) FILTER (
                    WHERE o."{column}"
                    IS DISTINCT FROM n."{column}"
                ) AS changed_records
            FROM previous o
            INNER JOIN repeated n
                ON {join_sql}
            """
            for column in columns
        ]

        run_query(
            connection,
            "1. Changes by source field",
            " UNION ALL ".join(field_queries)
        )

        # 2. Determine which dates contain revisions.

        run_query(
            connection,
            "2. Revisions by measurement date",
            f"""
            SELECT
                CAST(measurement_start AS DATE)
                    AS measurement_date,
                change_type,
                COUNT(*) AS records
            FROM {view}
            WHERE change_type IN (
                'measurement_fields_changed',
                'reporting_metadata_changed'
            )
            GROUP BY measurement_date, change_type
            ORDER BY measurement_date, change_type
            """
        )

        # 3. Establish revision depth relative to
        # the previous station measurement boundary.

        run_query(
            connection,
            "3. Measurement revision depth",
            f"""
            WITH coverage AS (
                SELECT
                    Samplingpoint,
                    MAX("End") AS latest_end
                FROM previous
                GROUP BY Samplingpoint
            ),
            revisions AS (
                SELECT
                    c.sampling_point,
                    c.measurement_start,
                    c.measurement_end,
                    p.latest_end,
                    date_diff(
                        'second',
                        c.measurement_end,
                        p.latest_end
                    ) / 3600.0 AS hours_behind_boundary
                FROM {view} c
                JOIN coverage p
                    ON c.sampling_point = p.Samplingpoint
                WHERE c.change_type =
                    'measurement_fields_changed'
            )
            SELECT
                COUNT(*) AS revised_records,
                MIN(measurement_start)
                    AS earliest_revised_start,
                MAX(measurement_end)
                    AS latest_revised_end,
                MIN(hours_behind_boundary)
                    AS minimum_hours_behind,
                ROUND(AVG(hours_behind_boundary), 2)
                    AS mean_hours_behind,
                MAX(hours_behind_boundary)
                    AS maximum_hours_behind
            FROM revisions
            """
        )

        # 4. Inspect revisions without validity changes.

        run_query(
            connection,
            "4. Measurement revisions without validity changes",
            f"""
            SELECT
                sampling_point,
                measurement_start,
                measurement_end,
                old_value,
                new_value,
                old_validity,
                new_validity,
                old_verification,
                new_verification
            FROM {view}
            WHERE change_type =
                  'measurement_fields_changed'
              AND old_validity
                  IS NOT DISTINCT FROM new_validity
            ORDER BY sampling_point, measurement_start
            """
        )

        # 5. Assess the station-level distribution.

        run_query(
            connection,
            "5. Measurement revisions by sampling point",
            f"""
            SELECT
                sampling_point,
                COUNT(*) AS revised_records,
                MIN(measurement_start)
                    AS earliest_revised_start,
                MAX(measurement_end)
                    AS latest_revised_end
            FROM {view}
            WHERE change_type =
                  'measurement_fields_changed'
            GROUP BY sampling_point
            ORDER BY revised_records DESC, sampling_point
            """
        )

        # 6. Assess provider reporting timestamp changes.
        # These are not publication latency measurements.

        run_query(
            connection,
            "6. ResultTime changes",
            f"""
            SELECT
                change_type,
                COUNT(*) AS records,
                COUNT(*) FILTER (
                    WHERE new_result_time > old_result_time
                ) AS result_time_increased,
                COUNT(*) FILTER (
                    WHERE new_result_time < old_result_time
                ) AS result_time_decreased,
                COUNT(*) FILTER (
                    WHERE new_result_time
                        IS NOT DISTINCT FROM old_result_time
                ) AS result_time_unchanged
            FROM {view}
            WHERE change_type IN (
                'measurement_fields_changed',
                'reporting_metadata_changed'
            )
            GROUP BY change_type
            ORDER BY change_type
            """
        )

    print("\nE2A REVISION TIMING PROFILE COMPLETE")


if __name__ == "__main__":
    main()
