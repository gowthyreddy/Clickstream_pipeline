with events as (

    select * from {{ ref('stg_events') }}

),

session_stats as (

    select
        session_id,

        -- event counts
        count(*)                                           as total_events,
        countif(event_type = 'clicks')                    as total_clicks,
        countif(event_type = 'carts')                     as total_carts,
        countif(event_type = 'orders')                    as total_orders,

        -- conversion flag
        max(case when event_type = 'orders' then 1 else 0 end) = 1 as converted,

        -- session timing
        min(event_timestamp)                               as session_start,
        max(event_timestamp)                               as session_end,
        timestamp_diff(
            max(event_timestamp),
            min(event_timestamp),
            second
        )                                                  as duration_seconds,

        -- first event date for partitioning
        min(event_date)                                    as session_date

    from events
    group by session_id

)

select * from session_stats