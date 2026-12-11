#!/usr/bin/env bash

set -euo pipefail

# Resolve the repository root regardless of the
# directory from which this script is executed.
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"

# Configure persistent local Dagster storage.
export DAGSTER_HOME="$PROJECT_ROOT/.dagster_home"

mkdir -p "$DAGSTER_HOME"

# Apply the version-controlled instance configuration.
cp "$PROJECT_ROOT/config/dagster.yaml" \
   "$DAGSTER_HOME/dagster.yaml"

echo "=== Starting Dagster ==="
echo "Project root: $PROJECT_ROOT"
echo "Dagster home: $DAGSTER_HOME"

# Launch the local development services.
exec uv run --locked dg dev
