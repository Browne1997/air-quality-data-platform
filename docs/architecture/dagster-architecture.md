# Dagster Architecture

## Purpose

Dagster provides orchestration for the Air Quality Data
Platform, from data ingestion through machine learning.

Dagster coordinates and observes work. It is not the
primary analytical database or model registry.

## Core components

### Webserver

Provides the graphical interface for:

- Asset catalogues and lineage
- Run execution and monitoring
- Automation management
- Deployment inspection
- Operational troubleshooting

### Daemon process

Performs background orchestration activities.

Configured daemon types:

| Daemon | Responsibility |
|---|---|
| AssetDaemon | Asset automation evaluation |
| BackfillDaemon | Historical partition processing coordination |
| FreshnessDaemon | Freshness evaluation |
| QueuedRunCoordinatorDaemon | Run queue coordination |
| SchedulerDaemon | Time-based automation |
| SensorDaemon | Event-based automation |

Daemon heartbeats indicate whether background orchestration
services are reporting their operational status.

A healthy daemon does not necessarily mean that the data
produced by a pipeline is correct.

### Code location

A loadable collection of Dagster definitions associated
with a Python environment and entry point.

Current code location:

air-quality-data-platform

Python module:

air_quality_data_platform.definitions

The project initially uses one code location to avoid
unnecessary deployment complexity.

### Dagster instance

Maintains orchestration state, including:

- Run records
- Event metadata
- Materialization history
- Schedule and sensor state
- Runtime configuration

## Control plane and data plane

The control plane coordinates and records work.

The data plane performs data ingestion, processing,
storage, feature engineering and model training.

Dagster provides orchestration capabilities within the
control plane, while run workers execute data processing code.

## Current storage architecture

The local Dagster instance uses SQLite and filesystem storage.

Observed database files:

- .dagster_home/history/runs.db
- .dagster_home/history/runs/index.db
- .dagster_home/schedules/schedules.db

The exploratory air quality dataset is stored separately
under data/exploration/eea/.

## Planned architecture

The following technologies are planned or under consideration:

- Parquet: persistent analytical data files
- DuckDB: local analytical SQL processing
- Polars: dataframe transformations
- dbt: SQL transformation management, where appropriate
- MLflow: experiment tracking and model lifecycle management
- Docker: reproducible service deployment
- PostgreSQL: potential future orchestration storage backend

These technologies are not yet implemented.

## Storage separation

Dagster orchestration metadata, analytical datasets and
machine learning artifacts have different storage requirements.

Object storage such as S3 or Azure Blob may be appropriate
for datasets, compute logs and model artifacts.

Object storage is not a direct replacement for Dagster's
relational orchestration metadata database.

## Future deployment evolution

The initial environment is intentionally local.

Containerisation and external database services will be
introduced only when justified by the learning objectives
and operational requirements.
