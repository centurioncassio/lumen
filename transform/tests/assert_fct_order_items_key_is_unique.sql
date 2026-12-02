-- Grain of fct_order_items: (order_id, order_item_id) must be unique.
select order_id, order_item_id
from {{ ref('fct_order_items') }}
group by order_id, order_item_id
having count(*) > 1
