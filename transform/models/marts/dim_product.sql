-- One row per product. Categories missing from the translation table keep the
-- Portuguese name; products without a category are labelled 'unknown'.
select
    p.product_id,
    coalesce(p.product_category_name, 'unknown') as category_name_pt,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category_name,
    p.product_weight_g
from {{ ref('stg_products') }} as p
left join {{ ref('stg_product_category_translation') }} as t
    on p.product_category_name = t.product_category_name
