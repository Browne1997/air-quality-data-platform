# ADR 0006 - Measurement Quality Policy

## Status

Accepted for platform architecture.

Final model-specific eligibility policies remain open.

## Date

2026-12-08

## Context

The EEA measurement dataset contains separate validity
and verification flags.

Initial exploration conservatively selected observations
with Validity = 1 and Verification = 1.

Official EEA reporting guidance established that
additional validity codes represent valid measurements
affected by instrument detection limits.

Treating every non-1 validity code as invalid would
unnecessarily exclude provider-valid observations.

## References

EEA Air Quality e-Reporting implementation guidance,
version 2.0.1, page 49:

https://www.eionet.europa.eu/aqportal/doc/IPR%20guidance_2.0.1_final.pdf#page=49

Observation validity vocabulary:

https://dd.eionet.europa.eu/vocabulary/aq/observationvalidity/view

Observation verification vocabulary:

https://dd.eionet.europa.eu/vocabulary/aq/observationverification/view

The individual vocabulary pages were inaccessible
during exploration. The implementation guidance
was used as the semantic reference.

Current vocabulary compatibility should be checked
before production implementation.

## Decision

Separate source quality, platform quality and
model-specific eligibility.

### Bronze

Preserve original measurements and source quality flags.

Do not destructively remove invalid observations.

Do not replace source concentrations or quality flags.

### Silver

Interpret recognised source quality flags.

Preserve original concentrations and flag values.

Represent provider validity, verification status
and detection-limit status separately.

Validate schema, timestamps, units, numerical values
and reference data relationships.

Unknown quality codes must remain distinguishable
from recognised codes and must not silently become valid.

### Gold

Apply explicit model-specific eligibility policies.

Historical training initially requires verified
observations.

Compare strict and provider-valid selection policies
where appropriate.

Below-detection-limit measurements must remain
identifiable.

Do not assume that provider validity guarantees
model eligibility.

### Operational forecasting

Operational observations may have different
verification states from historical observations.

Operational eligibility requires separate assessment
of source availability, quality and publication latency.

## Alternatives considered

### Strict flag-1-only policy

Advantages:
- Simple and conservative.
- Avoids detection-limit interpretation issues.

Disadvantages:
- Excludes additional provider-valid measurements.
- Reduces historical data availability.

### Include all provider-valid observations

Advantages:
- Retains more historical observations.
- Respects provider validity classifications.

Disadvantages:
- Detection-limit measurements may require special
  statistical or modelling treatment.

### Separate source validity and model eligibility

Advantages:
- Preserves source semantics.
- Supports multiple modelling policies.
- Improves reproducibility and auditability.
- Avoids destructive transformations.

Disadvantages:
- Requires additional quality fields and tests.
- Requires explicit policy configuration.

Selected approach: separate source validity and
model eligibility.

## Exploratory evidence

Historical dataset:
Portugal PM2.5, E1a, 2025.

Hourly observations: 227,762.

Strict eligible observations: 179,702.

Provider-valid verified observations: 190,325.

Additional observations: 10,623.

Sampling points meeting the exploratory 90 percent
annual coverage threshold:

- Strict policy: 13
- Revised policy: 15

Three hourly sampling points benefited from the
revised interpretation.

Olivais remained unchanged at 8,724 eligible hours
and 99.589 percent annual coverage.

## Consequences

Quality interpretation must be reproducible and
versioned.

Future Dagster asset checks should validate
recognised quality codes and transformation rules.

Future MLflow experiments should record the
quality policy used to construct training datasets.

The original raw measurements remain unchanged.

## Outstanding decisions

- Final modelling treatment of detection-limit values.
- Operational verification eligibility.
- Imputation policy.
- Production coverage thresholds.
- Measurement availability at forecast issuance.
- Final feature and target eligibility rules.
