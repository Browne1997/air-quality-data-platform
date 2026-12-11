# ADR 0005: DuckDB as the Initial Analytical Engine

## Status

Accepted for local dataset exploration.

## Date

2026-12-07

## Context

The Air Quality Data Platform requires an analytical
engine for inspecting and transforming historical
air quality measurements supplied as Parquet files.

The project is initially developed locally using
WSL Ubuntu, Python, uv and Dagster.

## Decision

Use DuckDB as the initial analytical SQL engine.

DuckDB is installed as a project runtime dependency
rather than a development-only dependency.

The initial installed version is 2.0.1.

Use in-memory connections for exploratory profiling.

## Rationale

DuckDB supports:

- Direct querying of Parquet files.
- SQL-based analytical processing.
- Schema discovery.
- Multi-file querying.
- Aggregations and window functions.
- Embedded execution without a database server.
- Optional persistent analytical databases.

This reduces infrastructure complexity during the
initial learning and development stages.

## Alternatives considered

### PostgreSQL

A client-server relational database with strong
transactional and concurrent access capabilities.

Not required for the initial file-based exploration.

### Pandas or Polars

Dataframe libraries suitable for data processing.

These may complement DuckDB later, particularly
for feature engineering and model preparation.

## Consequences

Positive:

- Minimal infrastructure requirements.
- Direct access to source Parquet files.
- Practical analytical SQL experience.
- Straightforward integration with Python and Dagster.

Limitations:

- In-memory views disappear when connections close.
- Persistent storage requires explicit configuration.
- DuckDB is not a replacement for every transactional
  database workload.

## Separation of responsibilities

Dagster orchestrates pipeline execution.

DuckDB performs analytical queries and transformations.

Parquet stores source and potentially processed data.

SQLite currently stores Dagster instance metadata.

MLflow will later track machine learning experiments
and model artifacts.

## Verification evidence

- DuckDB version: 2.0.1
- Dependency resolution: 106 packages
- Lockfile consistency: PASS
- SQL execution test: PASS
- Direct Parquet schema discovery: PASS
- Multi-file Parquet querying: PASS

## Future considerations

Evaluate persistent DuckDB storage, SQL transformation
management and PostgreSQL when the project develops
requirements that justify their introduction.
