{{ config(
    materialized='table',
    schema='CORE'
) }}

with activity_dates as (

    select event_time::date as activity_date
    from {{ ref('int_web_events') }}

    union all

    select event_time::date
    from {{ ref('int_mobile_events') }}

    union all

    select transaction_time::date
    from {{ ref('int_pos_transactions') }}

),

date_bounds as (

    select
        min(activity_date) as start_date,
        max(activity_date) as end_date
    from activity_dates

),

numbers as (

    select
        row_number() over (order by seq4()) - 1 as n
    from table(generator(rowcount => 36600))

),

calendar as (

    select
        dateadd(day, n.n, b.start_date)::date as full_date
    from numbers n
    cross join date_bounds b
    where n.n <= datediff(day, b.start_date, b.end_date)

)

select
    to_char(full_date, 'YYYYMMDD')::number(8,0) as date_key,
    full_date,
    year(full_date) as calendar_year,
    quarter(full_date) as calendar_quarter,
    month(full_date) as calendar_month,
    day(full_date) as day_of_month,
    dayofweekiso(full_date) as day_of_week,
    weekiso(full_date) as iso_week,
    yearofweekiso(full_date) as iso_week_year,
    dayofweekiso(full_date) in (6, 7) as is_weekend

from calendar

union all

select
    0::number(8,0),
    null::date,
    null::number,
    null::number,
    null::number,
    null::number,
    null::number,
    null::number,
    null::number,
    null::boolean
