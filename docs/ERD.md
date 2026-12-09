# Entity Relationship Diagram

## Star schema

```mermaid
erDiagram
    FCT_SALES {
        varchar sales_key PK
        varchar order_id
        int order_item_id
        varchar customer_key FK
        varchar product_key FK
        varchar seller_key FK
        int order_date_key FK
        varchar order_status
        decimal price_brl
        decimal freight_brl
        decimal total_brl
        decimal fx_rate
        date fx_rate_date
        int fx_gap_days
        decimal price_usd
        decimal freight_usd
        decimal total_usd
    }

    DIM_CUSTOMER {
        varchar customer_key PK
        varchar zip_code_prefix
        varchar city
        varchar state
        datetime first_order_at
        datetime last_order_at
        int orders_count
    }

    DIM_PRODUCT {
        varchar product_key PK
        varchar category_pt
        varchar category_en
        decimal weight_g
        decimal length_cm
        decimal height_cm
        decimal width_cm
    }

    DIM_SELLER {
        varchar seller_key PK
        varchar zip_code_prefix
        varchar city
        varchar state
    }

    DIM_DATE {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        varchar month_name
        int day
        int day_of_week
        varchar day_name
        int week_of_year
        bit is_weekend
    }

    DIM_CUSTOMER ||--o{ FCT_SALES : "customer_key"
    DIM_PRODUCT ||--o{ FCT_SALES : "product_key"
    DIM_SELLER ||--o{ FCT_SALES : "seller_key"
    DIM_DATE ||--o{ FCT_SALES : "order_date_key"
```

## Source-to-model relationships

```mermaid
erDiagram
    OLIST_CUSTOMERS {
        varchar customer_id PK
        varchar customer_unique_id
        varchar customer_zip_code_prefix
        varchar customer_city
        varchar customer_state
    }

    OLIST_ORDERS {
        varchar order_id PK
        varchar customer_id FK
        varchar order_status
        datetime order_purchase_timestamp
    }

    OLIST_ORDER_ITEMS {
        varchar order_id PK
        int order_item_id PK
        varchar product_id FK
        varchar seller_id FK
        decimal price
        decimal freight_value
    }

    OLIST_PRODUCTS {
        varchar product_id PK
        varchar product_category_name
        decimal product_weight_g
        decimal product_length_cm
        decimal product_height_cm
        decimal product_width_cm
    }

    OLIST_SELLERS {
        varchar seller_id PK
        varchar seller_zip_code_prefix
        varchar seller_city
        varchar seller_state
    }

    PRODUCT_CATEGORY_TRANSLATION {
        varchar product_category_name PK
        varchar product_category_name_english
    }

    EXCHANGE_RATES {
        date date PK
        decimal rate
    }

    OLIST_CUSTOMERS ||--o{ OLIST_ORDERS : places
    OLIST_ORDERS ||--o{ OLIST_ORDER_ITEMS : contains
    OLIST_PRODUCTS ||--o{ OLIST_ORDER_ITEMS : appears_in
    OLIST_SELLERS ||--o{ OLIST_ORDER_ITEMS : fulfills
    OLIST_PRODUCTS }o--|| PRODUCT_CATEGORY_TRANSLATION : translated_by
```
