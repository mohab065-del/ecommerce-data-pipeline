-- SQL Server DDL for the Olist e-commerce star schema
-- Run this script in the target database.

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'marts')
    EXEC('CREATE SCHEMA marts');
GO

IF OBJECT_ID('marts.fct_sales', 'U') IS NOT NULL
    DROP TABLE marts.fct_sales;
IF OBJECT_ID('marts.dim_customer', 'U') IS NOT NULL
    DROP TABLE marts.dim_customer;
IF OBJECT_ID('marts.dim_product', 'U') IS NOT NULL
    DROP TABLE marts.dim_product;
IF OBJECT_ID('marts.dim_seller', 'U') IS NOT NULL
    DROP TABLE marts.dim_seller;
IF OBJECT_ID('marts.dim_date', 'U') IS NOT NULL
    DROP TABLE marts.dim_date;
GO

CREATE TABLE marts.dim_customer (
    customer_key       VARCHAR(32)  NOT NULL,
    zip_code_prefix    VARCHAR(10)  NULL,
    city               VARCHAR(100) NULL,
    state              VARCHAR(2)   NULL,
    first_order_at     DATETIME2    NULL,
    last_order_at      DATETIME2    NULL,
    orders_count       INT          NULL,
    CONSTRAINT pk_dim_customer PRIMARY KEY (customer_key)
);

CREATE TABLE marts.dim_product (
    product_key        VARCHAR(32)   NOT NULL,
    category_pt        VARCHAR(100)  NULL,
    category_en        VARCHAR(100)  NULL,
    weight_g           DECIMAL(12,2) NULL,
    length_cm          DECIMAL(12,2) NULL,
    height_cm          DECIMAL(12,2) NULL,
    width_cm           DECIMAL(12,2) NULL,
    CONSTRAINT pk_dim_product PRIMARY KEY (product_key)
);

CREATE TABLE marts.dim_seller (
    seller_key         VARCHAR(32)  NOT NULL,
    zip_code_prefix    VARCHAR(10)  NULL,
    city               VARCHAR(100) NULL,
    state              VARCHAR(2)   NULL,
    CONSTRAINT pk_dim_seller PRIMARY KEY (seller_key)
);

CREATE TABLE marts.dim_date (
    date_key           INT          NOT NULL,
    full_date          DATE         NOT NULL,
    year               INT          NULL,
    quarter            INT          NULL,
    month              INT          NULL,
    month_name         VARCHAR(20)  NULL,
    day                INT          NULL,
    day_of_week        INT          NULL,
    day_name           VARCHAR(20)  NULL,
    week_of_year       INT          NULL,
    is_weekend         BIT          NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key)
);

CREATE TABLE marts.fct_sales (
    sales_key          VARCHAR(64)   NOT NULL,
    order_id           VARCHAR(32)   NOT NULL,
    order_item_id      INT           NOT NULL,
    customer_key       VARCHAR(32)   NOT NULL,
    product_key        VARCHAR(32)   NOT NULL,
    seller_key         VARCHAR(32)   NOT NULL,
    order_date_key     INT           NOT NULL,
    order_status       VARCHAR(20)   NULL,
    price_brl          DECIMAL(12,2) NULL,
    freight_brl        DECIMAL(12,2) NULL,
    total_brl          DECIMAL(12,2) NULL,
    fx_rate            DECIMAL(18,8) NULL,
    fx_rate_date       DATE          NULL,
    fx_gap_days        INT           NULL,
    price_usd          DECIMAL(18,2) NULL,
    freight_usd        DECIMAL(18,2) NULL,
    total_usd          DECIMAL(18,2) NULL,
    CONSTRAINT pk_fct_sales PRIMARY KEY (sales_key),
    CONSTRAINT fk_fct_sales_customer
        FOREIGN KEY (customer_key) REFERENCES marts.dim_customer(customer_key),
    CONSTRAINT fk_fct_sales_product
        FOREIGN KEY (product_key) REFERENCES marts.dim_product(product_key),
    CONSTRAINT fk_fct_sales_seller
        FOREIGN KEY (seller_key) REFERENCES marts.dim_seller(seller_key),
    CONSTRAINT fk_fct_sales_date
        FOREIGN KEY (order_date_key) REFERENCES marts.dim_date(date_key)
);

CREATE INDEX ix_fct_sales_date
    ON marts.fct_sales(order_date_key);
CREATE INDEX ix_fct_sales_customer
    ON marts.fct_sales(customer_key);
CREATE INDEX ix_fct_sales_product
    ON marts.fct_sales(product_key);
CREATE INDEX ix_fct_sales_seller
    ON marts.fct_sales(seller_key);
CREATE INDEX ix_fct_sales_status_date
    ON marts.fct_sales(order_status, order_date_key);
GO
