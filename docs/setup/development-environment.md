# Development Environment

## Purpose

This document records the development environment, installation
procedure, verification steps and troubleshooting notes for the
Air Quality Data Platform.

## Initial Environment

Verified: 2026-12-07

| Component | Version |
|---|---|
| Operating system | Ubuntu 26.04.1 LTS (WSL) |
| IDE | Visual Studio Code |
| Git | 2.53.0 |
| System Python | 3.14.4 |
| uv | 0.13.13 |
| uvx | 0.13.13 |
| Project Python | 3.12.16 |

## Repository Setup

The GitHub repository was created and cloned into the WSL
Linux filesystem before project initialisation.

The repository initially contained only the .git directory
and had no commits.

## Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Verify the installation:

```bash
uv --version
uvx --version
```

## Install Project Python

```bash
uv python install 3.12
uv python list --only-installed
uv python find 3.12
```

Python 3.12.16 was successfully installed and managed by uv.

The Ubuntu system Python installation remains unchanged.

## Inspect Dagster Scaffolding CLI

```bash
uvx --python 3.12 create-dagster@latest --help
uvx --python 3.12 create-dagster@latest project --help
```

The CLI confirmed that an existing directory can be used
as the project destination by passing "." as the path.

## Troubleshooting

### Shell environment file not found

The following command returned an error:

```bash
source "$HOME/.local/bin/env"
```

Error: No such file or directory.

Both uv and uvx were already accessible through PATH.
Version verification succeeded, so no corrective action
was required.

## Verification Status

- Git repository: PASS
- WSL environment: PASS
- uv installation: PASS
- uvx installation: PASS
- Managed Python installation: PASS
- Dagster scaffolding CLI: PASS
- Dagster project dependency installation: PENDING
- Dagster UI startup: PENDING

## References

- https://docs.astral.sh/uv/
- https://docs.dagster.io/

## Project Dependency Installation

Install the project dependencies using:

```bash
uv sync
```

This resolves dependencies, generates uv.lock,
creates the .venv virtual environment and installs
the local project in editable mode.

### Verified Installation

Verified: 2026-12-07

| Component | Result |
|---|---|
| Project Python | 3.12.16 |
| Dagster | 1.13.32 |
| Dagster CLI | 1.13.32 |
| Resolved packages | 105 |
| Lockfile consistency | PASS |
| Virtual environment | PASS |

### Verification Commands

```bash
uv run python --version
uv run python -c "import sys; print(sys.executable)"
uv run python -c "import dagster; print(dagster.__version__)"
uv run dg --version
uv pip list
uv lock --check
```

## VS Code Interpreter Configuration

### Procedure

1. Open the project using VS Code connected to WSL.
2. Install the Microsoft Python extension in WSL.
3. Reload the VS Code window.
4. Open a Python source file.
5. Open the command palette using Ctrl+Shift+P.
6. Select Python: Select Interpreter.
7. Select the project's .venv/bin/python interpreter.
8. Open a new integrated terminal.

### Troubleshooting

The Python: Select Interpreter command was initially
unavailable.

Installing or enabling Python support within the WSL
environment resolved the issue.

VS Code extensions may need to be installed separately
within remote development environments.

### Verification Commands

```bash
python --version
which python
echo "$VIRTUAL_ENV"
python -c "import dagster; print(dagster.__version__)"
uv run python -c "import sys; print(sys.executable)"
```

### Acceptance Results

- Python 3.12.16: PASS
- Project interpreter selected: PASS
- Automatic terminal activation: PASS
- Virtual environment path: PASS
- Dagster 1.13.32 import: PASS
- VS Code and uv interpreter consistency: PASS

The optional editor-based execution test was not
performed because the selected interpreter and
terminal verification provided sufficient evidence.

## Learning Outcomes

- System Python and project Python are independent.
- A virtual environment isolates project dependencies.
- uv.lock provides reproducible dependency resolution.
- VS Code must use the correct project interpreter.
- Remote VS Code extensions operate within WSL.
- Interpreter selection and terminal activation are
  separate behaviours that should both be verified.

## Phase 1E Acceptance

Status: PASS

The project development environment is configured
and ready for Dagster runtime validation.

Dagster definitions validation and webserver startup
remain pending under Phase 1F.
