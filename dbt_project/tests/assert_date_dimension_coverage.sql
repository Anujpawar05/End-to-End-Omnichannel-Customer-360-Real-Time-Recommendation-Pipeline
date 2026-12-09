{{ config(severity='error') }}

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

expected as (

    select
        min(activity_date) as start_date,
        max(activity_date) as end_date
    from activity_dates

),

actual as (

    select
        min(full_date) as start_date,
        max(full_date) as end_date,
        count(*) as date_count,
        count(distinct full_date) as distinct_dates
    from {{ ref('dim_date') }}
    where date_key <> 0

),

unknown_member as (

    select count(*) as member_count
    from {{ ref('dim_date') }}
    where date_key = 0
      and full_date is null

)

select
    e.start_date as expected_start,
    e.end_date as expected_end,
    a.start_date as actual_start,
    a.end_date as actual_end,
    a.date_count,
    a.distinct_dates,
    u.member_count

from expected e
cross join actual a
cross join unknown_member u

where e.start_date is distinct from a.start_date
   or e.end_date is distinct from a.end_date
   or a.date_count <> coalesce(
       datediff(day, e.start_date, e.end_date) + 1, 0
   )
   or a.date_count <> a.distinct_dates
   or u.member_count <> 1
