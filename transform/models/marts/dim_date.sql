-- Calendar covering every purchase date in the data.
with bounds as (
    select
        cast(min(purchased_at) as date) as first_day,
        cast(max(purchased_at) as date) as last_day
    from {{ ref('stg_orders') }}
),

days as (
    select cast(day as date) as date_day
    from bounds, generate_series(first_day, last_day, interval 1 day) as t(day)
)

select
    date_day,
    year(date_day) as year,
    quarter(date_day) as quarter,
    month(date_day) as month,
    cast(date_trunc('month', date_day) as date) as month_start,
    isodow(date_day) as iso_day_of_week
from days
