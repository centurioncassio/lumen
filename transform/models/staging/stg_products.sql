select
    product_id,
    product_category_name,
    product_weight_g
from {{ source('raw', 'products') }}
