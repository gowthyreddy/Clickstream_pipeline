with source as (

    select * from {{ source('otto_raw', 'events_raw') }}

),

renamed as (

    select
        -- ids
        cast(session_id     as INT64)       as session_id,
        cast(aid            as INT64)       as item_id,

        -- event attributes
        event_type,

        -- timestamps
        cast(ts             as INT64)       as ts_millis,
        timestamp_millis(cast(ts as INT64)) as event_timestamp,
        date(timestamp_millis(cast(ts as INT64))) as event_date,
        extract(hour from timestamp_millis(cast(ts as INT64))) as event_hour,
        extract(dayofweek from timestamp_millis(cast(ts as INT64))) as day_of_week,

        -- session level fields carried forward from mongo
        cast(total_events   as INT64)       as session_total_events,
        cast(converted      as BOOL)        as session_converted,

        -- pipeline metadata
        _ingested_at

    from source

)

select * from renamed