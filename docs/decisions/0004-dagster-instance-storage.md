# ADR-0004: Persistent Local Dagster Instance Storage

## Status

Accepted

## Date

2026-12-07

## Context

The initial Dagster development runtime used a temporary
instance directory that would be removed on normal shutdown.

The project requires consistent orchestration state across
development sessions.

## Alternatives considered

1. Temporary Dagster instance storage.
2. Persistent local SQLite and filesystem storage.
3. PostgreSQL-backed instance storage.

## Decision

Use persistent local instance storage under:

.dagster_home/

Configure DAGSTER_HOME through a reusable startup script.

Maintain instance configuration in:

config/dagster.yaml

Exclude generated runtime state from Git.

## Rationale

Local SQLite storage is sufficient for the initial
single-developer environment.

This avoids introducing a separate database service
before it is required.

A reusable startup script prevents accidental use of
temporary instance storage in subsequent sessions.

Version-controlled configuration supports reproducibility.

## Consequences

Positive:

- Persistent local orchestration state.
- Minimal infrastructure requirements.
- Repeatable startup procedure.
- Configuration changes can be reviewed through Git.

Limitations:

- Local storage is not a shared production database.
- Persistence does not provide backups or high availability.
- Runtime state remains specific to the local machine.

## Future considerations

PostgreSQL may be introduced during containerisation or
production-style deployment exercises.

S3 or Azure Blob storage may be introduced for datasets,
compute logs or machine learning artifacts.

Changing the metadata database and changing the physical
storage location are separate architectural decisions.

## Verification

Persistent SQLite database files were observed on 2026-12-07.

Dagster restarted successfully using the persistent instance.

Scripted startup and browser accessibility were confirmed.

Actual run-history retention across restarts remains
to be tested after the first asset materialization.
