# ADR-0001: Project Scope and Learning Objectives

## Status

Accepted

## Date

2026-12-07

## Context

The Air Quality Data Platform is an independent learning
and portfolio project designed to develop practical data
engineering, data orchestration and MLOps skills.

The primary objective is data engineering rather than
machine learning model optimisation.

## Decision

Develop an end-to-end air quality data platform using
Dagster for orchestration and MLflow for machine learning
lifecycle management.

The initial machine learning objective is to predict
PM2.5 concentration at a monitoring station 24 hours ahead.

## Initial Scope

- Geography: Lisbon, Portugal
- Temporal granularity: Hourly
- Historical assessment period: 2025
- Primary pollutant: PM2.5
- Secondary pollutants: PM10, NO2 and O3
- Architecture: Bronze, Silver and Gold data layers
- Initial storage: Parquet
- Analytical database: DuckDB
- Development environment: VS Code and WSL Ubuntu

## Candidate Data Sources

- European Environment Agency (EEA)
- OpenAQ
- Open-Meteo
- Lisboa Aberta
- UCI Beijing Multi-Site Air Quality Dataset

UCI will be used for controlled development and testing.
It will not be combined indiscriminately with Lisbon data.

## Rationale

Air quality monitoring introduces realistic engineering
challenges including:

- Multiple independent data sources
- Historical and incremental ingestion
- Time-series data
- Missing and duplicate observations
- Schema and unit standardisation
- Geospatial and temporal joins
- Data quality and reproducibility
- Automated pipeline execution
- Machine learning lifecycle management

## Alternatives Considered

### Static machine learning dataset

Simpler to implement but provides fewer opportunities
to develop ingestion and orchestration skills.

### Fully cloud-native platform

Provides infrastructure experience but introduces
unnecessary complexity during the initial learning phase.

## Consequences

The platform will be developed incrementally.

Docker, cloud infrastructure, dbt and MLflow will be
introduced when they address specific engineering needs.

## Outstanding Validation

Lisbon station coverage and historical completeness
remain unverified.

A provisional minimum coverage threshold of 90 percent
will be assessed using actual hourly PM2.5 observations.

Data source licensing, API limitations and automated
download mechanisms must also be verified.

## Documentation Policy

Each development phase must document its implementation,
commands, architectural decisions, alternatives, tests,
known limitations and learning outcomes before closure.
