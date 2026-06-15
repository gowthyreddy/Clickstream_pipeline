with items as (

    select * from {{ ref('stg_items') }}

)

select
    item_id,

    -- interaction counts
    total_interactions,
    total_clicks,
    total_carts,
    total_orders,
    unique_sessions,
    click_to_order_rate,

    -- popularity tier
    case
        when total_clicks >= 1000 then 'high'
        when total_clicks >= 100  then 'medium'
        else 'low'
    end as popularity_tier,

    -- rank by clicks
    row_number() over (order by total_clicks desc) as popularity_rank

from items