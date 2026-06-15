with date_spine as (

    select
        date_add('2022-01-01', interval n day) as date
    from unnest(generate_array(0, 365)) as n

),

final as (

    select
        format_date('%Y%m%d', date)             as date_id,
        date,
        extract(year        from date)          as year,
        extract(month       from date)          as month,
        extract(day         from date)          as day,
        extract(quarter     from date)          as quarter,
        extract(dayofweek   from date)          as day_of_week_num,
        format_date('%A',   date)               as day_name,
        format_date('%B',   date)               as month_name,
        case
            when extract(dayofweek from date) in (1, 7) then true
            else false
        end                                     as is_weekend

    from date_spine

)

select * from final