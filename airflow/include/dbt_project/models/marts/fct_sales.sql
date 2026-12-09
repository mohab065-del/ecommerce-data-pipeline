{{ config(
    materialized='incremental',
    unique_key='sales_key',
    post_hook=[
        "{{ create_index(this, 'ix_fct_sales_date', ['order_date_key']) }}",
        "{{ create_index(this, 'ix_fct_sales_customer', ['customer_key']) }}",
        "{{ create_index(this, 'ix_fct_sales_product', ['product_key']) }}",
        "{{ create_index(this, 'ix_fct_sales_seller', ['seller_key']) }}",
        "{{ create_index(this, 'ix_fct_sales_status_date', ['order_status', 'order_date_key']) }}"
    ]
) }}

with
{% if is_incremental() %}
watermark as (
    select coalesce(max(source_loaded_at), cast('1900-01-01' as datetime2)) as value
    from {{ this }}
),
unresolved_fx as (
    select distinct sales_key
    from {{ this }}
    where fx_rate is null
),
{% endif %}
joined as (
    select
        i.order_id,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        i.price,
        i.freight_value,
        o.purchase_date,
        o.order_status,
        c.customer_unique_id,
        (
            select max(v)
            from (values (i.loaded_at), (o.loaded_at), (c.loaded_at)) as t(v)
        ) as source_loaded_at
    from {{ ref('stg_order_items') }} i
    join {{ ref('stg_orders') }} o on o.order_id = i.order_id
    left join {{ ref('stg_customers') }} c on c.customer_id = o.customer_id
    {% if is_incremental() %}
    cross join watermark w
    left join unresolved_fx u on u.sales_key = concat(i.order_id, '-', i.order_item_id)
    where i.loaded_at > w.value
        or o.loaded_at > w.value
        or c.loaded_at > w.value
        or u.sales_key is not null
    {% endif %}
),
order_dates as (
    select distinct purchase_date
    from joined
    where purchase_date is not null
),
date_fx as (
    select
        d.purchase_date,
        fx.rate_date,
        fx.brl_to_usd
    from order_dates d
    outer apply (
        select top 1 r.rate_date, r.brl_to_usd
        from {{ ref('stg_fx_rates') }} r
        where r.rate_date <= d.purchase_date
        order by r.rate_date desc
    ) fx
)
select
    concat(j.order_id, '-', j.order_item_id) as sales_key,
    j.order_id,
    j.order_item_id,
    j.customer_unique_id as customer_key,
    j.product_id as product_key,
    j.seller_id as seller_key,
    convert(int, convert(char(8), j.purchase_date, 112)) as order_date_key,
    j.order_status,
    j.price as price_brl,
    j.freight_value as freight_brl,
    j.price + j.freight_value as total_brl,
    fx.brl_to_usd as fx_rate,
    fx.rate_date as fx_rate_date,
    datediff(day, fx.rate_date, j.purchase_date) as fx_gap_days,
    round(j.price * fx.brl_to_usd, 2) as price_usd,
    round(j.freight_value * fx.brl_to_usd, 2) as freight_usd,
    round((j.price + j.freight_value) * fx.brl_to_usd, 2) as total_usd,
    j.source_loaded_at
from joined j
left join date_fx fx on fx.purchase_date = j.purchase_date
