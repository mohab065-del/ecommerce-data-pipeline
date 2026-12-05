{{ config(
    materialized='incremental',
    unique_key='customer_key',
    post_hook=["{{ create_index(this, 'ux_dim_customer_key', ['customer_key']) }}"]
) }}

with watermark as (
    {% if is_incremental() %}
    select coalesce(max(source_loaded_at), cast('1900-01-01' as datetime2)) as value from {{ this }}
    {% else %}
    select cast('1900-01-01' as datetime2) as value
    {% endif %}
),
affected as (
    select distinct c.customer_unique_id
    from {{ ref('stg_customers') }} c
    left join {{ ref('stg_orders') }} o on o.customer_id = c.customer_id
    cross join watermark w
    where c.loaded_at > w.value or o.loaded_at > w.value
),
latest as (
    select customer_unique_id, zip_code_prefix, city, state
    from (
        select
            c.customer_unique_id,
            c.zip_code_prefix,
            c.city,
            c.state,
            row_number() over (
                partition by c.customer_unique_id
                order by o.purchased_at desc
            ) as rn
        from {{ ref('stg_customers') }} c
        join affected a on a.customer_unique_id = c.customer_unique_id
        left join {{ ref('stg_orders') }} o on o.customer_id = c.customer_id
    ) x
    where rn = 1
),
agg as (
    select
        c.customer_unique_id,
        min(o.purchased_at) as first_order_at,
        max(o.purchased_at) as last_order_at,
        count(distinct o.order_id) as orders_count,
        max(case when o.loaded_at is null or c.loaded_at >= o.loaded_at then c.loaded_at else o.loaded_at end) as source_loaded_at
    from {{ ref('stg_customers') }} c
    join affected a on a.customer_unique_id = c.customer_unique_id
    left join {{ ref('stg_orders') }} o on o.customer_id = c.customer_id
    group by c.customer_unique_id
)
select
    l.customer_unique_id as customer_key,
    l.zip_code_prefix,
    l.city,
    l.state,
    a.first_order_at,
    a.last_order_at,
    a.orders_count,
    a.source_loaded_at
from latest l
join agg a on a.customer_unique_id = l.customer_unique_id