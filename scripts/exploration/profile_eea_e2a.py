"""Profile recent EEA E2a operational measurements."""

import json
from pathlib import Path

import duckdb

from profile_eea import DATA_DIRECTORY, run_query


PROJECT_ROOT = Path(__file__).resolve().parents[2]

E2A_DIRECTORY = (
    PROJECT_ROOT
    / "data/exploration/eea/e2a/extracted"
)

REQUEST_PATH = (
    PROJECT_ROOT
    / "artifacts/exploration/eea-e2a-request.json"
)

OLIVAIS = "PT/SPO-PT03071_06001_100"


def get_schema(connection, path):

    relation = connection.read_parquet(str(path))

    return {
        name: str(dtype)
        for name, dtype in zip(
            relation.columns,
            relation.types
        )
    }


def main():

    files = sorted(E2A_DIRECTORY.rglob("*.parquet"))

    historical_files = sorted(
        DATA_DIRECTORY.glob("*.parquet")
    )

    if not files:
        raise FileNotFoundError("No E2a files found")

    if not historical_files:
        raise FileNotFoundError("No E1a files found")

    request = json.loads(
        REQUEST_PATH.read_text(encoding="utf-8")
    )

    print("=== EEA E2a operational profiling ===")
    print(f"E2a files: {len(files)}")
    print(f"E1a files: {len(historical_files)}")

    print("\n=== Original request parameters ===")
    print(json.dumps(request, indent=2))

    with duckdb.connect(":memory:") as connection:

        # Compare individual source schemas.

        historical_schema = get_schema(
            connection,
            historical_files[0]
        )

        operational_schema = get_schema(
            connection,
            files[0]
        )

        print("\n=== 1. E1a reference schema ===")

        for name, dtype in historical_schema.items():
            print(f"{name}: {dtype}")

        print("\n=== 2. E2a reference schema ===")

        for name, dtype in operational_schema.items():
            print(f"{name}: {dtype}")

        mismatches = []

        for path in files:

            schema = get_schema(connection, path)

            if schema != operational_schema:
                mismatches.append(path.name)

        print(
            "\nE2a internal schema mismatches:",
            len(mismatches)
        )

        for name in mismatches:
            print(name)

        print(
            "E1a/E2a reference schema match:",
            historical_schema == operational_schema
        )

        print(
            "E2a-only columns:",
            sorted(
                operational_schema.keys()
                - historical_schema.keys()
            )
        )

        print(
            "E1a-only columns:",
            sorted(
                historical_schema.keys()
                - operational_schema.keys()
            )
        )

        for name in sorted(
            historical_schema.keys()
            & operational_schema.keys()
        ):
            if historical_schema[name] != operational_schema[name]:
                print(
                    f"Type mismatch: {name}: "
                    f"{historical_schema[name]} -> "
                    f"{operational_schema[name]}"
                )

        required = {
            "Samplingpoint",
            "Pollutant",
            "Start",
            "End",
            "Value",
            "Unit",
            "AggType",
            "Validity",
            "Verification",
            "ResultTime"
        }

        for path in files:

            missing = required - get_schema(
                connection,
                path
            ).keys()

            assert not missing, (
                f"{path.name}: missing columns {missing}"
            )

        print("Required column validation: PASS")

        connection.read_parquet(
            [str(path) for path in files],
            union_by_name=True,
            filename=True
        ).create_view("operational")

        connection.read_parquet(
            [str(path) for path in historical_files],
            union_by_name=True
        ).create_view("historical")

        run_query(
            connection,
            "3. Operational dataset overview",
            """
            SELECT
                COUNT(*) AS records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points,
                COUNT(DISTINCT filename)
                    AS nonempty_files,
                MIN(Start) AS earliest_start,
                MAX("End") AS latest_end,
                MIN(ResultTime) AS earliest_result_time,
                MAX(ResultTime) AS latest_result_time
            FROM operational
            """
        )

        run_query(
            connection,
            "4. Pollutants, units and aggregation",
            """
            SELECT
                Pollutant,
                Unit,
                AggType,
                COUNT(*) AS records,
                COUNT(DISTINCT Samplingpoint)
                    AS sampling_points
            FROM operational
            GROUP BY Pollutant, Unit, AggType
            ORDER BY records DESC
            """
        )

        run_query(
            connection,
            "5. Operational quality flag combinations",
            """
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records,
                COUNT(*) FILTER (
                    WHERE Value = 0
                ) AS zero_values,
                COUNT(*) FILTER (
                    WHERE Value IS NULL
                ) AS null_values
            FROM operational
            GROUP BY Validity, Verification
            ORDER BY records DESC
            """
        )

        run_query(
            connection,
            "6. Coverage by operational sampling point",
            """
            SELECT
                Samplingpoint,
                COUNT(*) AS records,
                COUNT(DISTINCT Start)
                    AS distinct_starts,
                MIN(Start) AS earliest_start,
                MAX("End") AS latest_end,
                COUNT(*) FILTER (
                    WHERE Validity IN (1, 2, 3)
                ) AS provider_valid_records
            FROM operational
            GROUP BY Samplingpoint
            ORDER BY latest_end DESC, Samplingpoint
            """
        )

        run_query(
            connection,
            "7. Duplicate candidate keys",
            """
            WITH duplicates AS (
                SELECT
                    Samplingpoint,
                    Pollutant,
                    AggType,
                    Start,
                    "End",
                    COUNT(*) AS records
                FROM operational
                GROUP BY
                    Samplingpoint,
                    Pollutant,
                    AggType,
                    Start,
                    "End"
                HAVING COUNT(*) > 1
            )
            SELECT
                COUNT(*) AS duplicate_groups,
                COALESCE(SUM(records - 1), 0)
                    AS excess_records
            FROM duplicates
            """
        )

        run_query(
            connection,
            "8. Missing values and hourly intervals",
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE Samplingpoint IS NULL
                ) AS missing_sampling_point,

                COUNT(*) FILTER (
                    WHERE Start IS NULL
                       OR "End" IS NULL
                ) AS missing_timestamps,

                COUNT(*) FILTER (
                    WHERE Value IS NULL
                ) AS missing_concentration,

                COUNT(*) FILTER (
                    WHERE Validity IS NULL
                       OR Verification IS NULL
                ) AS missing_quality_flags,

                COUNT(*) FILTER (
                    WHERE AggType = 'hour'
                      AND "End" <>
                          Start + INTERVAL '1 hour'
                ) AS unexpected_hourly_intervals,

                COUNT(*) FILTER (
                    WHERE AggType = 'hour'
                      AND Start <>
                          date_trunc('hour', Start)
                ) AS unaligned_hourly_starts

            FROM operational
            """
        )

        run_query(
            connection,
            "9. Historical and operational point overlap",
            """
            WITH h AS (
                SELECT DISTINCT Samplingpoint
                FROM historical
                WHERE AggType = 'hour'
            ),
            o AS (
                SELECT DISTINCT Samplingpoint
                FROM operational
                WHERE AggType = 'hour'
            )
            SELECT
                CASE
                    WHEN h.Samplingpoint IS NULL
                        THEN 'operational_only'
                    WHEN o.Samplingpoint IS NULL
                        THEN 'historical_only'
                    ELSE 'both'
                END AS presence,
                COUNT(*) AS sampling_points
            FROM h
            FULL OUTER JOIN o
                ON h.Samplingpoint = o.Samplingpoint
            GROUP BY presence
            ORDER BY presence
            """
        )

        run_query(
            connection,
            "10. Historical and operational differences",
            """
            WITH h AS (
                SELECT DISTINCT Samplingpoint
                FROM historical
                WHERE AggType = 'hour'
            ),
            o AS (
                SELECT DISTINCT Samplingpoint
                FROM operational
                WHERE AggType = 'hour'
            )
            SELECT
                COALESCE(
                    h.Samplingpoint,
                    o.Samplingpoint
                ) AS sampling_point,
                CASE
                    WHEN h.Samplingpoint IS NULL
                        THEN 'operational_only'
                    ELSE 'historical_only'
                END AS presence
            FROM h
            FULL OUTER JOIN o
                ON h.Samplingpoint = o.Samplingpoint
            WHERE h.Samplingpoint IS NULL
               OR o.Samplingpoint IS NULL
            ORDER BY presence, sampling_point
            """
        )

        run_query(
            connection,
            "11. Olivais operational overview",
            f"""
            SELECT
                COUNT(*) AS records,
                COUNT(DISTINCT Start)
                    AS distinct_starts,
                MIN(Start) AS earliest_start,
                MAX("End") AS latest_end,
                COUNT(*) FILTER (
                    WHERE Validity IN (1, 2, 3)
                      AND Value IS NOT NULL
                      AND isfinite(CAST(Value AS DOUBLE))
                ) AS provider_valid_finite_records,
                COUNT(*) FILTER (
                    WHERE Verification = 1
                ) AS verified_records
            FROM operational
            WHERE Samplingpoint = '{OLIVAIS}'
            """
        )

        run_query(
            connection,
            "12. Olivais quality flag combinations",
            f"""
            SELECT
                Validity,
                Verification,
                COUNT(*) AS records
            FROM operational
            WHERE Samplingpoint = '{OLIVAIS}'
            GROUP BY Validity, Verification
            ORDER BY records DESC
            """
        )

        run_query(
            connection,
            "13. Latest 24 Olivais observations",
            f"""
            SELECT
                Start,
                "End",
                Value,
                Unit,
                Validity,
                Verification,
                ResultTime
            FROM operational
            WHERE Samplingpoint = '{OLIVAIS}'
            ORDER BY Start DESC
            LIMIT 24
            """
        )

        run_query(
            connection,
            "14. Olivais internal timestamp gaps",
            f"""
            WITH timestamps AS (
                SELECT DISTINCT Start
                FROM operational
                WHERE Samplingpoint = '{OLIVAIS}'
                  AND AggType = 'hour'
                  AND Start IS NOT NULL
            ),
            ordered AS (
                SELECT
                    Start,
                    LAG(Start) OVER (
                        ORDER BY Start
                    ) AS previous_start
                FROM timestamps
            )
            SELECT
                previous_start,
                Start AS next_start,
                date_diff(
                    'hour',
                    previous_start,
                    Start
                ) - 1 AS missing_hours
            FROM ordered
            WHERE Start >
                  previous_start + INTERVAL '1 hour'
            ORDER BY previous_start
            """
        )

    print("\nE2A OPERATIONAL PROFILING COMPLETE")


if __name__ == "__main__":
    main()
