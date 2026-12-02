-- One row per order. Monetary columns are kept separate so KPI definitions
-- (e.g. what counts as revenue) are made explicitly downstream, not here.
with items as (
    select
        order_id,
        count(*) as items_count,
        sum(price) as items_value,
        sum(freight_value) as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select
        order_id,
        sum(payment_value) as payment_value
    from {{ ref('stg_order_payments') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.order_status,
    o.purchased_at,
    cast(o.purchased_at as date) as purchase_date,
    o.delivered_to_customer_at,
    o.estimated_delivery_at,
    coalesce(i.items_count, 0) as items_count,
    coalesce(i.items_value, 0) as items_value,
    coalesce(i.freight_value, 0) as freight_value,
    coalesce(i.items_value, 0) + coalesce(i.freight_value, 0) as order_value,
    coalesce(p.payment_value, 0) as payment_value
from {{ ref('stg_orders') }} as o
left join items as i on o.order_id = i.order_id
left join payments as p on o.order_id = p.order_id
