# Learning Notes 01: Data Platform Foundations

## Learning objectives

- Establish a reproducible Python project.
- Understand data orchestration infrastructure.
- Separate configuration from runtime state.
- Understand storage technologies and responsibilities.
- Automate operational procedures.

## 1. Reproducibility

A project should be reproducible on another machine.

Relevant project files:

- .python-version
- pyproject.toml
- uv.lock

A dependency declaration describes requirements.
A lockfile records resolved dependency versions.

## 2. Environment isolation

The project uses a dedicated Python virtual environment.

This prevents project dependencies from interfering with
the operating system or unrelated Python projects.

The operating system Python and project Python may differ.

## 3. Configuration as code

Infrastructure configuration should be version-controlled
where practical.

Example:

config/dagster.yaml

Generated databases, credentials and runtime state should
not normally be committed to source control.

## 4. Control plane versus data plane

The control plane coordinates, schedules and records work.

The data plane performs the actual data processing.

Dagster provides orchestration and observability.
Parquet and DuckDB will support analytical data processing.

## 5. Daemons and health checks

Daemons are background workers that perform orchestration
activities.

Heartbeats provide evidence of daemon liveness.

A service health check is different from a data quality
check or a data freshness check.

## 6. Storage architecture

Storage location, storage technology and data format are
separate concepts.

Examples:

- Location: local disk, NAS or cloud infrastructure.
- Technology: SQLite, PostgreSQL or object storage.
- Format: Parquet, CSV, JSON or database records.

SQLite is an embedded relational database.
PostgreSQL is a client-server relational database.
S3 and Azure Blob provide object storage.

Different platform components have different storage needs.

## 7. Persistence

Persistent storage retains state across application sessions.

Persistence is not equivalent to backup, replication
or high availability.

Dagster uses persistent local instance storage to retain
orchestration metadata across development sessions.

## 8. Operational automation

The startup script automates environment initialization.

Benefits:

- Repeatability
- Portability
- Reduced manual configuration errors
- Consistent runtime behaviour

## 9. Idempotency

An idempotent operation can be repeated without introducing
unintended additional changes.

Example:

mkdir -p .dagster_home

Future ingestion pipelines should also be designed to
avoid duplicate records when processing the same inputs.

## 10. Fail-fast behaviour

Operational scripts should detect important failures
rather than continue with an invalid environment.

The startup script uses:

set -euo pipefail

## 11. Separation of concerns

Each technology should have a defined responsibility.

Planned responsibilities:

| Technology | Responsibility |
|---|---|
| Dagster | Orchestration |
| Parquet | Analytical data format |
| DuckDB | Analytical SQL processing |
| Polars | Dataframe processing |
| MLflow | ML experiment and model lifecycle tracking |
| Docker | Containerised execution |
| Git | Source and configuration version control |

## Practical exercises completed

- Initialized a Dagster project.
- Installed and pinned Python 3.12.
- Created a virtual environment using uv.
- Generated and validated a dependency lockfile.
- Configured VS Code's Python interpreter.
- Validated Dagster definitions.
- Launched the Dagster webserver.
- Inspected daemon health and heartbeats.
- Configured persistent instance storage.
- Inspected generated SQLite database files.
- Created version-controlled instance configuration.
- Launched Dagster using a reusable startup script.

## Future exercises

- Inspect Parquet datasets using DuckDB.
- Establish dataset provenance.
- Implement the first Dagster asset.
- Test run-history persistence.
- Implement partitioned ingestion.
- Introduce data quality checks.
- Build a reproducible machine learning pipeline.

## Foundation completion update

Date: 2026-12-11

The original future exercises included Parquet
exploration and dataset provenance.

Both have now been completed.

Additional completed exercises include:

- Historical EEA Parquet profiling using DuckDB.
- Measurement quality and temporal continuity analysis.
- Reference metadata reconciliation.
- Geographic station matching.
- Operational EEA API acquisition.
- Overlapping snapshot reconciliation.
- Measurement revision analysis.
- Source timezone normalisation.
- Operational freshness diagnostics.
- Historical weather acquisition.
- Weather and air-quality temporal alignment.
- Archived forecast-run comparison.
- Simulated point-in-time forecast selection.
- Metadata-driven operational weather acquisition.
- Machine-readable project configuration.
- Repository readiness auditing.

## 12. Source control versus data storage

Git should contain source code, configuration,
documentation and reproducibility metadata.

Large or generated datasets, runtime databases,
virtual environments and credentials should normally
remain outside Git.

Provenance manifests can be version-controlled without
committing the datasets they describe.

## 13. Repository hygiene

Before committing a repository, inspect:

- Repository identity.
- Remote references.
- Files eligible for tracking.
- File sizes.
- Ignore rules.
- Dependency consistency.
- Syntax validity.
- Credential exposure.

An ignored file is not necessarily deleted.

Git exclusion prevents ordinary tracking but does not
replace credential management or data security.

## 14. Acceptance gates

A project milestone should have defined evidence
requirements and explicit closure criteria.

A successful exploratory API request does not prove
that an unattended production pipeline is reliable.

Unresolved requirements should be assigned to the
implementation stage where they must be addressed.

## 15. Configuration versus implementation

A machine-readable configuration file describes
intended system behaviour.

Its existence does not establish that the application
loads, validates or enforces that configuration.

The initial project configuration will be integrated
during pipeline implementation.

## Remaining practical exercises

- Implement the first Dagster asset.
- Test actual run-history persistence.
- Implement partitioned ingestion.
- Introduce data quality checks.
- Build reproducible training datasets.
- Implement machine learning and MLflow.
- Deploy and monitor the operational pipeline.

## 16. Foundation closure and Git workflow

Date: 2026-12-11

The technical foundation was committed and published
successfully.

Initial baseline:

    888846c1c8ea446ae455383b7769ccc11f369bac

The initial commit contained 57 files.

The development workflow uses:

- main: accepted stable baselines.
- dev: integrated development.
- feature branches: isolated implementation tasks.

Local and remote main and dev branches were verified
against the same technical foundation commit.

Git author identity and remote authentication are
separate concerns.

The initial commit required author identity configuration.

The initial push failed because the first commit had
not yet been created. Both issues were resolved.

The foundation is accepted and closed.

Phase 2 introduces actual Dagster ingestion assets.
