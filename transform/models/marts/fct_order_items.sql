-- One row per order item (order_id + order_item_id).
select
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.customer_id,
    o.order_status,
    cast(o.purchased_at as date) as purchase_date,
    i.price,
    i.freight_value
from {{ ref('stg_order_items') }} as i
inner join {{ ref('stg_orders') }} as o on i.order_id = o.order_id
