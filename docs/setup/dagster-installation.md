# Dagster Installation and Local Runtime

## Purpose

Establish a reproducible local Dagster development environment
for the Air Quality Data Platform.

## Verified environment

- Operating system: Ubuntu 26.04.1 LTS under WSL
- Python: 3.12.16
- uv: 0.13.13
- Dagster: 1.13.32
- Dagster CLI: 1.13.32
- Development environment: VS Code with WSL

## Project initialization

The project was initialized using the official Dagster
project scaffolding CLI.

```bash
uvx --python 3.12 create-dagster@latest project .
```

Python 3.12 was selected to provide a stable foundation
for the planned data engineering and machine learning stack.

## Dependency installation

```bash
uv sync --locked
```

The pyproject.toml file declares project dependencies.
The uv.lock file records the resolved dependency versions.

## Validate the environment

```bash
uv run python --version
uv run dg --version
uv lock --check
uv run dg check defs
uv run dg list defs
```

An empty definitions list is expected before assets,
jobs, schedules and sensors are implemented.

## Start Dagster

From the repository root:

```bash
./scripts/start-dagster.sh
```

Access the local UI at:

http://localhost:3000

Stop the development services using Ctrl+C.

## Startup script responsibilities

The startup script:

1. Dynamically resolves the repository root.
2. Sets DAGSTER_HOME.
3. Creates the persistent runtime directory if required.
4. Copies the version-controlled instance configuration.
5. Starts Dagster using locked project dependencies.

## Persistent storage

The local instance uses:

.dagster_home/

This directory is excluded from Git.

The source configuration is maintained in:

config/dagster.yaml

The runtime configuration is copied into DAGSTER_HOME
during startup.

## Troubleshooting

### Temporary storage warning

Check that DAGSTER_HOME is correctly configured.
Prefer the project startup script over manual startup.

### Missing dagster.yaml warning

Verify that config/dagster.yaml exists and is copied
into DAGSTER_HOME by the startup script.

### Definitions fail to load

Run:

uv run dg check defs

### Incorrect Python interpreter

Select the project .venv/bin/python interpreter in VS Code.

### Lockfile inconsistency

Run uv lock --check and investigate dependency changes
before deliberately updating the lockfile.

## Acceptance evidence

Date: 2026-12-07

- Project Python interpreter verified.
- Dependency lockfile validated.
- Dagster definitions loaded successfully.
- Webserver startup verified.
- Browser accessibility confirmed.
- Persistent SQLite storage files observed.
- Five displayed daemons reported healthy statuses.
- Scripted startup completed successfully.
- Runtime storage excluded from Git.

Actual run-history persistence will be tested after
the first asset materialization.
