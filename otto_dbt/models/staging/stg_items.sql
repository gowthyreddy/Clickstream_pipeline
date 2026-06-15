with events as (

    select * from {{ ref('stg_events') }}

),

item_stats as (

    select
        item_id,

        -- interaction counts
        count(*)                            as total_interactions,
        countif(event_type = 'clicks')      as total_clicks,
        countif(event_type = 'carts')       as total_carts,
        countif(event_type = 'orders')      as total_orders,

        -- conversion rate
        round(
            countif(event_type = 'orders') / nullif(countif(event_type = 'clicks'), 0),
            4
        )                                   as click_to_order_rate,

        -- popularity rank will be added in marts
        count(distinct session_id)          as unique_sessions

    from events
    group by item_id

)

select * from item_stats