# Air Quality Data Platform

An end-to-end data engineering and machine-learning
learning project for air-quality monitoring and prediction.

The project explores reproducible data acquisition,
asset-based orchestration, analytical data storage,
temporal feature engineering and operational forecasting.

## Project objective

Predict hourly PM2.5 concentration at a monitoring
station 24 hours after forecast issuance.

The initial implementation focuses on Olivais, Lisbon,
Portugal.

The architecture is intended to support additional
stations and pollutants through configuration.

## Current status

Phase 1: Project foundation.

Technical foundation and source feasibility have passed.

Final foundation documentation and Git workflow
establishment are in progress.

Automated ingestion assets, training pipelines and
operational prediction services are not yet implemented.

## Proposed architecture

```mermaid
flowchart TD
    EEA[EEA historical and operational measurements]
    APA[EEA and APA reference metadata]
    WEATHER[Open-Meteo weather and forecasts]

    EEA --> BRONZE
    APA --> BRONZE
    WEATHER --> BRONZE

    BRONZE[Bronze: raw data and provenance]
    BRONZE --> SILVER[Silver: normalised records]
    SILVER --> GOLD[Gold: point-in-time features]

    GOLD --> TRAIN[Model training]
    GOLD --> INFERENCE[Operational inference]

    TRAIN --> MLFLOW[MLflow tracking and model artifacts]
    MLFLOW --> INFERENCE

    INFERENCE --> MONITOR[Predictions and monitoring]

    DAGSTER[Dagster orchestration]
    DAGSTER -.-> BRONZE
    DAGSTER -.-> SILVER
    DAGSTER -.-> GOLD
    DAGSTER -.-> TRAIN
    DAGSTER -.-> INFERENCE
```

This diagram represents the target architecture,
not the currently implemented pipeline.

## Technology stack

| Technology | Responsibility | Status |
|---|---|---|
| Python 3.12 | Application development | Installed |
| uv | Dependency and environment management | Installed |
| Dagster | Orchestration and observability | Configured |
| DuckDB | Analytical processing | Installed |
| Parquet | Analytical storage format | Explored |
| SQLite | Local Dagster instance storage | Configured |
| Polars | Candidate dataframe processing | Planned |
| MLflow | ML experiment and model lifecycle management | Planned |
| Docker | Containerised execution | Planned |
| Git and GitHub | Version control | Baseline in progress |

## Data sources

| Source | Purpose |
|---|---|
| EEA E1a | Validated historical air-quality measurements |
| EEA E2a | Operational air-quality measurements |
| EEA metadata | Station and sampling-point attributes |
| APA | Station geography |
| Open-Meteo ERA5 | Historical weather analysis |
| ECMWF archived forecasts | Candidate historical forecast features |
| ECMWF model metadata | Operational model discovery |
| ECMWF Single Runs | Operational weather forecasts |

Source licensing, attribution and applicable API
usage restrictions remain subject to verification.

See the data-source documentation for findings
and limitations.

## Initial station

| Attribute | Value |
|---|---|
| Station | Olivais |
| EEA station ID | PT03071 |
| APA station ID | 3071 |
| Pollutant | PM2.5 |
| Historical reference period | 2025 |
| Prediction horizon | 24 hours after issuance |

## Getting started

### Prerequisites

- Linux or WSL Ubuntu.
- Git.
- uv.
- VS Code recommended.

### Clone the repository

Once the initial baseline has been published:

```bash
git clone https://github.com/Browne1997/air-quality-data-platform.git
cd air-quality-data-platform
```

### Install the project environment

```bash
uv python install 3.12.16
uv sync --locked
```

The project Python version is defined in .python-version.

Dependency versions are recorded in uv.lock.

### Validate the environment

```bash
uv run --locked python --version
uv lock --check
uv run --locked dg check defs
```

### Start Dagster

```bash
./scripts/start-dagster.sh
```

Open the Dagster UI:

http://127.0.0.1:3000

The startup script configures persistent local
Dagster instance storage in .dagster_home.

Keep the terminal running while using Dagster.

Use Ctrl+C to stop the development services.

The foundation currently contains no implemented
Dagster assets, jobs, schedules or sensors.

## Repository structure

```text
air-quality-data-platform/
├── config/
│   ├── dagster.yaml
│   └── project.yaml
├── docs/
│   ├── acceptance/
│   ├── architecture/
│   ├── data-sources/
│   ├── decisions/
│   ├── learning-notes/
│   ├── setup/
│   └── roadmap.md
├── manifests/
├── scripts/
│   ├── exploration/
│   └── start-dagster.sh
├── src/
│   └── air_quality_data_platform/
├── tests/
├── .gitignore
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

## Local data and runtime state

The following are intentionally excluded from Git:

- data/
- artifacts/
- .venv/
- .dagster_home/
- mlruns/
- mlartifacts/
- Local databases.
- Credentials and environment secrets.

The repository contains provenance manifests rather
than the original downloaded datasets.

Cloning the repository does not recreate the local
exploration data automatically.

The exploration scripts require their corresponding
local input files.

Some exploration scripts perform network acquisition.
Review their behaviour before executing them.

## Documentation

- [Development environment](docs/setup/development-environment.md)
- [Dagster installation](docs/setup/dagster-installation.md)
- [Dagster architecture](docs/architecture/dagster-architecture.md)
- [Foundation acceptance](docs/acceptance/phase-01-foundation.md)
- [Implementation roadmap](docs/roadmap.md)
- [Data-source documentation](docs/data-sources/)
- [Architecture decisions](docs/decisions/)
- [Learning notes](docs/learning-notes/)
- [Provenance manifests](manifests/)

## Project roadmap

1. Project foundation.
2. Dagster assets and automated ingestion.
3. Bronze, Silver and Gold data layers.
4. Weather pipeline integration.
5. Data quality and orchestration automation.
6. Feature engineering and training datasets.
7. Machine learning and MLflow.
8. Operational forecasting and monitoring.
9. Containerisation, CI/CD and deployment.

Detailed implementation gates are maintained in
docs/roadmap.md.

## Project limitations

This is a development and learning project.

Source feasibility does not establish predictive
performance or production readiness.

Historical availability, source quality policies,
licensing and training-serving consistency require
additional implementation-stage validation.
