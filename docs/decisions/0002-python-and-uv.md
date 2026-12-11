# ADR-0002: Python and Dependency Management

## Status

Accepted

## Date

2026-12-07

## Context

The WSL Ubuntu environment provides Python 3.14.4 as
its system Python interpreter.

The project requires a reproducible environment that
will eventually support data engineering and machine
learning dependencies.

## Options Considered

- System Python with pip
- Python venv with pip
- Conda
- Poetry
- uv

## Decision

Use uv for Python version management, dependency
management and virtual environment management.

Use Python 3.12.16 as the initial project interpreter.

## Rationale

- Mature Python version for ecosystem compatibility
- Independent management of the project interpreter
- Reproducible dependency resolution
- Lockfile support
- Fast environment creation
- Compatibility with future CI and Docker workflows

Python 3.12 is a project compatibility decision,
not a mandatory Dagster requirement.

## Consequences

The system Python remains unchanged.

The project will maintain:

- .python-version
- pyproject.toml
- uv.lock

The project virtual environment will not be committed
to GitHub.

Dependency compatibility will be verified as new
technologies are introduced.

## References

- https://docs.astral.sh/uv/
- https://docs.dagster.io/
