# otto_dbt

dbt project for transforming raw OTTO clickstream data from BigQuery into a star schema for analytics.

## Models

**Staging** (`models/staging/`) — materialized as views
- `stg_events` — casts types, derives timestamp dimensions from epoch millis
- `stg_sessions` — session-level aggregations (event counts, duration, conversion)
- `stg_items` — item-level aggregations (interaction counts, click-to-order rate)

**Marts** (`models/marts/`) — materialized as tables
- `fct_events` — one row per event with surrogate key
- `fct_sessions` — one row per session with funnel classification
- `dim_date` — calendar dimension covering 2022
- `dim_items` — item dimension with popularity tiers
- `dim_event_type` — reference table for click / cart / order event types

## Commands

```bash
dbt deps      # install dbt_utils package
dbt run       # build all models
dbt test      # run source data quality tests
```

See the root [README](../README.md) for full setup and pipeline instructions.
