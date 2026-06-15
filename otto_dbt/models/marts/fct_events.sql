with events as (

    select * from {{ ref('stg_events') }}

)

select
    -- surrogate key
    {{ dbt_utils.generate_surrogate_key(['session_id', 'item_id', 'ts_millis']) }} as event_id,

    -- foreign keys
    session_id,
    item_id,
    event_date,
    event_hour,

    -- event attributes
    event_type,
    ts_millis,
    event_timestamp,
    day_of_week,

    -- session context
    session_converted,
    session_total_events

from events