{{ config(
    materialized='incremental',
    unique_key='product_key',
    post_hook=["{{ create_index(this, 'ux_dim_product_key', ['product_key']) }}"]
) }}

select
    product_id as product_key,
    coalesce(category_pt, 'unknown') as category_pt,
    coalesce(category_en, category_pt, 'unknown') as category_en,
    weight_g,
    length_cm,
    height_cm,
    width_cm,
    loaded_at as source_loaded_at
from {{ ref('stg_products') }}
{% if is_incremental() %}
where loaded_at > (
    select coalesce(max(source_loaded_at), cast('1900-01-01' as datetime2)) from {{ this }}
)
{% endif %}