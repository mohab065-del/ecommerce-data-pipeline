{{ config(
    materialized='incremental',
    unique_key='seller_key',
    post_hook=["{{ create_index(this, 'ux_dim_seller_key', ['seller_key']) }}"]
) }}

select
    seller_id as seller_key,
    zip_code_prefix,
    city,
    state,
    loaded_at as source_loaded_at
from {{ ref('stg_sellers') }}
{% if is_incremental() %}
where loaded_at > (
    select coalesce(max(source_loaded_at), cast('1900-01-01' as datetime2)) from {{ this }}
)
{% endif %}