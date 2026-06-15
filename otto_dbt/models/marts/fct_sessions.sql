with sessions as (

    select * from {{ ref('stg_sessions') }}

)

select
    session_id,

    -- metrics
    total_events,
    total_clicks,
    total_carts,
    total_orders,
    duration_seconds,

    -- flags
    converted,

    -- classify session type
    case
        when total_orders > 0  then 'converted'
        when total_carts  > 0  then 'carted'
        when total_clicks > 0  then 'clicked_only'
        else 'no_interaction'
    end as session_type,

    -- timing
    session_start,
    session_end,
    session_date

from sessions