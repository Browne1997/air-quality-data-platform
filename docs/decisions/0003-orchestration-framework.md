# ADR-0003: Select Dagster for Data Orchestration

## Status

Accepted

## Date

2026-12-07

## Context

The Air Quality Data Platform is an independent learning
project designed to develop practical data engineering
and MLOps skills.

The platform requires orchestration across historical
ingestion, recurring ingestion, validation, transformation,
feature engineering, model training and evaluation.

## Alternatives considered

- Apache Airflow
- Prefect
- Dagster
- Custom Python scripts and cron scheduling

## Decision

Use Dagster as the primary orchestration framework.

Begin with a single code location and an asset-oriented
approach to pipeline development.

## Rationale

Dagster provides capabilities relevant to the project:

- Asset-oriented orchestration
- Explicit data dependencies
- Asset lineage
- Partitioned processing
- Historical backfills
- Data quality checks
- Schedules and sensors
- Operational visibility
- Python-based development

The asset-oriented approach supports learning how data
products relate to one another throughout their lifecycle.

## Consequences

Positive:

- Explicit and observable data dependencies.
- Unified orchestration across data and ML workflows.
- Opportunities to learn production-oriented concepts.

Trade-offs:

- Additional framework concepts must be learned.
- Runtime infrastructure must be maintained.
- Dagster introduces orchestration-specific dependencies.

## Scope

Dagster will orchestrate the platform.

It will not replace analytical storage, transformation
engines or MLflow experiment tracking.
