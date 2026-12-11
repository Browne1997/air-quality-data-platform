# Learning Notes 06: Weather Forecasts and Point-in-Time Data

## 1. Reanalysis versus forecasts

Reanalysis reconstructs historical atmospheric conditions
using observations and numerical models.

Forecasts estimate future conditions using information
available to a model at its initialisation.

Historical reanalysis and historical forecasts are
therefore not interchangeable for predictive modelling.

## 2. Temporal data leakage

Leakage occurs when a training feature contains information
that would not have been available at prediction time.

Using realised weather at a future prediction target
can produce unrealistically optimistic model evaluation.

Archived forecasts are candidates for more realistic
historical features, provided their provenance and
availability assumptions are understood.

## 3. Model initialisation time

Initialisation time identifies the reference time of
a numerical weather forecast run.

It is not necessarily the time at which the forecast
became available to downstream users.

## 4. Valid time

Valid time identifies the timestamp for which a
forecast value applies.

Multiple forecast runs can predict the same valid time.

## 5. Forecast lead time

Forecast lead time is:

    valid time - model initialisation time

Two predictions for the same valid time may have
different lead times and different predicted values.

## 6. Availability and acquisition time

Provider-reported availability describes when the
provider reports that a model run became available.

Acquisition time describes when our system obtained it.

These are different temporal concepts.

A successful acquisition establishes that the response
was obtainable at that time, not necessarily when it
first became obtainable.

## 7. Prediction horizon versus weather lead

The PM2.5 prediction horizon is measured from PM2.5
forecast issuance to its target timestamp.

Weather lead is measured from weather model
initialisation to the weather valid timestamp.

Example:

- Weather model initialisation: 06:00 UTC.
- PM2.5 issuance: 13:00 UTC.
- PM2.5 target: 13:00 UTC the following day.
- PM2.5 prediction horizon: 24 hours.
- Weather forecast lead at target: 31 hours.

Training feature selection must account for this difference.

## 8. Composite keys

Valid time alone is insufficient to identify forecasts.

A proposed logical identity includes location, weather
model, model initialisation and valid time.

Snapshot identity may also be necessary to retain
revisions of the same logical forecast.

The exploration produced 144 forecast records across
two runs but only 84 distinct valid timestamps.

Deduplicating on valid time alone would discard
60 legitimate forecast records.

## 9. Point-in-time selection

For a historical issuance timestamp, select only inputs
that satisfy the applicable availability constraint.

A candidate forecast must also cover the required
valid timestamp.

Selecting the newest eligible run is one possible policy.

Assumed historical availability must remain explicitly
distinguishable from verified availability.

## 10. Schedules versus sensors

Schedules initiate work according to time.

Sensors evaluate conditions or external state.

EEA operational ingestion is a candidate for scheduled
acquisition with rolling revision reconciliation.

Weather ingestion is a candidate for sensor-driven
acquisition because new model availability can be
discovered through upstream metadata.

Sensors can be evaluated periodically without triggering
a new acquisition job on every evaluation.

## 11. Idempotency and recovery

Repeated discovery of the same model run should not
create unnecessary duplicate logical records.

However, a failed acquisition must remain recoverable.

Run discovery, execution, persistence and successful
materialisation are separate states.

Revisions and missed runs require explicit policies.

## 12. Provenance lineage

A raw forecast checksum establishes a fingerprint
of the acquired response bytes.

It does not establish scientific accuracy or model identity.

Retaining the metadata snapshot that caused a forecast
request provides additional acquisition lineage.

Our metadata-driven experiment preserved:

    metadata snapshot
        -> selected run
        -> request parameters
        -> forecast response
        -> validation evidence

## 13. Spatial representation

Gridded weather values are not necessarily measurements
at the requested station coordinates.

Preserve both requested coordinates and returned
grid coordinates.

Different weather models may use different grids.

## 14. Circular variables

Wind direction wraps around at 360 degrees.

For example, the arithmetic mean of 359 and 1 degrees
is 180 degrees, which is not the appropriate circular
average for those directions.

Sine and cosine transformations are candidate features
for representing direction without this discontinuity.

## 15. Missing values

Missing precipitation at lead zero must not automatically
be interpreted as zero precipitation.

Null, zero and unavailable are different data states.

The cause of missing values should be investigated and
the treatment documented before feature construction.

## 16. Training-serving consistency

Historical and operational data should follow consistent
schemas, temporal selection rules and feature transformations.

Matching column names and grid coordinates are useful
but insufficient to establish training-serving consistency.

Model versions, forecast leads, availability constraints,
measurement revisions and quality policies also matter.

## 17. Readiness-gated prediction

A successful weather acquisition does not by itself
establish PM2.5 forecast readiness.

The platform must also assess:

- Air-quality freshness.
- Historical feature completeness.
- Weather forecast coverage.
- Input availability at issuance.
- Data quality.
- Compatible model and feature versions.

The prediction should be deferred when required inputs
do not satisfy the final readiness policy.

## 18. Transferable engineering concepts

The concepts investigated here also apply to:

- Financial market data.
- Satellite observations.
- Ocean modelling.
- Inventory and demand forecasting.
- External API ingestion.
- Revised scientific datasets.

The central principle is to distinguish when a value
applies, when it became available, when it was acquired
and which version was used.
