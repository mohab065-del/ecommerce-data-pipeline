import os
from urllib.parse import quote_plus

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.dialects import mssql

from src.extraction.currency_extractor import fetch_exchange_rates
from src.extraction.olist_extractor import extract_csv_files


def clean_extracted_data(df_dict):
    required_tables = {
        "olist_orders_dataset": "olist_orders",
        "olist_customers_dataset": "olist_customers",
        "olist_products_dataset": "olist_products",
        "olist_order_items_dataset": "olist_order_items",
        "olist_sellers_dataset": "olist_sellers",
        "product_category_name_translation": "olist_category_translation",
        "exchange_rates": "exchange_rates"
    }

    cleaned_data = {}

    # Check that all required dataframes exist
    for source_name in required_tables:
        if source_name not in df_dict:
            raise ValueError(f"Missing required dataframe: {source_name}")

    # Make copies so we don't modify the original data
    for source_name, table_name in required_tables.items():
        df = df_dict[source_name].copy()

        # Remove extra spaces from text columns
        for column in df.select_dtypes(include=["object", "string"]).columns:
            df[column] = df[column].apply(
                lambda value: value.strip() if isinstance(value, str) else value
            )

        # Customers cleaning
        if table_name == "olist_customers":
            df["customer_zip_code_prefix"] = (
                df["customer_zip_code_prefix"]
                .astype(str)
                .str.replace(r"\.0$", "", regex=True)
                .str.zfill(5)
            )

        # Orders cleaning
        elif table_name == "olist_orders":
            date_columns = [
                "order_purchase_timestamp",
                "order_approved_at",
                "order_delivered_carrier_date",
                "order_delivered_customer_date",
                "order_estimated_delivery_date"
            ]

            for column in date_columns:
                df[column] = pd.to_datetime(df[column], errors="coerce")

        # Products cleaning
        elif table_name == "olist_products":
            numeric_columns = [
                "product_name_lenght",
                "product_description_lenght",
                "product_photos_qty",
                "product_weight_g",
                "product_length_cm",
                "product_height_cm",
                "product_width_cm"
            ]

            for column in numeric_columns:
                df[column] = pd.to_numeric(df[column], errors="coerce")

        # Order items cleaning
        elif table_name == "olist_order_items":
            df["shipping_limit_date"] = pd.to_datetime(
                df["shipping_limit_date"], errors="coerce"
            )

        # Exchange rates cleaning
        elif table_name == "exchange_rates":
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df["rate"] = pd.to_numeric(df["rate"], errors="coerce")

        cleaned_data[table_name] = df

    return cleaned_data


def load_to_sqlserver(df_dict, db_connection_string):
    engine = create_engine(db_connection_string)

    with engine.begin() as connection:
        for table_name, df in df_dict.items():
            df.to_sql(
                name=table_name,
                con=connection,
                if_exists="replace",
                index=False,
                chunksize=1000
            )

            print(f"Loaded {len(df)} rows into {table_name}")

    engine.dispose()


def build_connection_string():
    load_dotenv()
    parts = [
        "DRIVER={ODBC Driver 18 for SQL Server}",
        f"SERVER={os.environ['DB_SERVER']}",
        f"DATABASE={os.environ['DB_NAME']}",
        "TrustServerCertificate=yes",
    ]
    if os.getenv("DB_USER"):
        parts += [f"UID={os.environ['DB_USER']}", f"PWD={os.environ['DB_PASSWORD']}"]
    else:
        parts.append("Trusted_Connection=yes")
    return "mssql+pyodbc:///?odbc_connect=" + quote_plus(";".join(parts))


from sqlalchemy import inspect, text

KEYS = {
    "olist_orders": ["order_id"],
    "olist_customers": ["customer_id"],
    "olist_products": ["product_id"],
    "olist_order_items": ["order_id", "order_item_id"],
    "olist_sellers": ["seller_id"],
    "olist_category_translation": ["product_category_name"],
    "exchange_rates": ["date"],
}
LOADED_AT = "_loaded_at"
RAW_INDEXES = {
    "olist_orders": [
        ("ix_olist_orders_order_id", "order_id"),
    ],
    "olist_order_items": [
        ("ix_olist_order_items_order_item", "order_id, order_item_id"),
        ("ix_olist_order_items_product", "product_id"),
        ("ix_olist_order_items_seller", "seller_id"),
    ],
    "olist_customers": [
        ("ix_olist_customers_customer_id", "customer_id"),
    ],
    "olist_products": [
        ("ix_olist_products_product_id", "product_id"),
    ],
    "olist_sellers": [
        ("ix_olist_sellers_seller_id", "seller_id"),
    ],
    "exchange_rates": [
        ("ix_exchange_rates_date", "[date]"),
    ],
}


def sql_table_dtypes(table_name, df):
    """Map pandas columns to bounded SQL Server types that support joins and indexes."""
    dtypes = {}
    key_lengths = {
        "order_id": 32,
        "customer_id": 32,
        "customer_unique_id": 32,
        "product_id": 32,
        "seller_id": 32,
        "product_category_name": 64,
        "product_category_name_english": 64,
    }

    for column in df.columns:
        if column == LOADED_AT:
            dtypes[column] = mssql.DATETIME2()
        elif pd.api.types.is_datetime64_any_dtype(df[column]):
            dtypes[column] = mssql.DATETIME2()
        elif pd.api.types.is_integer_dtype(df[column]):
            dtypes[column] = mssql.BIGINT()
        elif pd.api.types.is_float_dtype(df[column]):
            dtypes[column] = mssql.FLOAT()
        elif pd.api.types.is_string_dtype(df[column]) or pd.api.types.is_object_dtype(df[column]):
            if column in key_lengths:
                length = key_lengths[column]
            else:
                max_length = int(df[column].dropna().astype(str).str.len().max() or 0)
                length = max(255, max_length)
                length = min(length, 4000)
            dtypes[column] = mssql.VARCHAR(length)

    return dtypes


def ensure_raw_indexes(connection, table_name):
    key_lengths = {
        "order_id": 32,
        "customer_id": 32,
        "product_id": 32,
        "order_item_id": 16,
        "seller_id": 32,
        "product_category_name": 64,
        "date": 16,
    }

    for key in KEYS[table_name]:
        column = connection.execute(text(f"""
            SELECT c.name, t.name AS type_name, c.max_length, c.is_nullable
            FROM sys.columns c
            JOIN sys.types t ON c.user_type_id = t.user_type_id
            WHERE c.object_id = OBJECT_ID(N'dbo.[{table_name}]')
              AND c.name = :column_name
        """), {"column_name": key}).mappings().first()

        if column and column["type_name"] in {"text", "ntext", "varchar", "nvarchar"}:
            length = key_lengths.get(key, 255)
            is_unbounded = column["max_length"] == -1
            is_too_long = (
                column["type_name"] in {"ntext", "text"}
                or is_unbounded
                or (
                    column["type_name"] in {"nvarchar", "nchar"}
                    and column["max_length"] > length * 2
                )
            )
            if is_too_long:
                nullability = "NULL" if column["is_nullable"] else "NOT NULL"
                connection.execute(text(
                    f"ALTER TABLE dbo.[{table_name}] "
                    f"ALTER COLUMN [{key}] VARCHAR({length}) {nullability}"
                ))

    for index_name, columns in RAW_INDEXES.get(table_name, []):
        connection.execute(text(f"""
            IF NOT EXISTS (
                SELECT 1
                FROM sys.indexes
                WHERE name = '{index_name}'
                  AND object_id = OBJECT_ID(N'dbo.[{table_name}]')
            )
            CREATE INDEX [{index_name}]
            ON dbo.[{table_name}] ({columns})
        """))


def fingerprint(df, columns):
    if not columns:
        return pd.Series("", index=df.index)
    if df.empty:
        return pd.Series(dtype=str)
    values = df[columns].astype(object).where(df[columns].notna(), "")
    return values.astype(str).apply("|".join, axis=1)


def latest_rate_date(connection_string):
    engine = create_engine(connection_string)
    try:
        if "exchange_rates" not in inspect(engine).get_table_names(schema="dbo"):
            return None
        with engine.connect() as connection:
            latest = connection.execute(text("SELECT MAX([date]) FROM dbo.exchange_rates")).scalar()
        return None if latest is None else pd.Timestamp(latest).strftime("%Y-%m-%d")
    finally:
        engine.dispose()


def load_incremental(df_dict, db_connection_string, full_refresh=False):
    engine = create_engine(db_connection_string, fast_executemany=True)
    existing = set(inspect(engine).get_table_names(schema="dbo"))
    loaded_at = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("s")
    with engine.begin() as connection:
        for table_name, df in df_dict.items():
            keys = KEYS[table_name]
            current = None
            if table_name in existing and not full_refresh:
                current = pd.read_sql(text(f"SELECT * FROM dbo.[{table_name}]"), connection)
                if set(current.columns) != set(df.columns) | {LOADED_AT}:
                    print(f"{table_name}: columns changed, running a full load")
                    current = None
            if current is None:
                full_df = df.assign(**{LOADED_AT: loaded_at})
                full_df.to_sql(
                    table_name,
                    connection,
                    schema="dbo",
                    if_exists="replace",
                    index=False,
                    chunksize=1000,
                    dtype=sql_table_dtypes(table_name, full_df),
                )
                ensure_raw_indexes(connection, table_name)
                print(f"{table_name}: {len(df)} rows loaded (full load)")
                continue

            df = df.drop_duplicates(subset=keys, keep="last").reset_index(drop=True)
            for key in keys:
                if pd.api.types.is_datetime64_any_dtype(df[key]):
                    df[key] = df[key].astype("datetime64[ns]")
                    current[key] = pd.to_datetime(current[key]).astype("datetime64[ns]")
            value_columns = [column for column in df.columns if column not in keys]
            known = current.drop_duplicates(subset=keys, keep="last")
            known = known.assign(_fp=fingerprint(known, value_columns))[keys + ["_fp"]]
            merged = df.assign(_fp=fingerprint(df, value_columns)).merge(
                known, on=keys, how="left", suffixes=("", "_db")
            )
            is_new = merged["_fp_db"].isna().to_numpy()
            is_changed = (merged["_fp_db"].notna() & (merged["_fp"] != merged["_fp_db"])).to_numpy()
            delta = df.loc[is_new | is_changed].assign(**{LOADED_AT: loaded_at})

            if is_changed.any():
                stage = f"_delta_{table_name}"
                key_df = df.loc[is_changed, keys]
                key_df.to_sql(
                    stage,
                    connection,
                    schema="dbo",
                    if_exists="replace",
                    index=False,
                    dtype=sql_table_dtypes(table_name, key_df),
                )
                condition = " AND ".join(f"t.[{key}] = d.[{key}]" for key in keys)
                connection.execute(text(f"DELETE t FROM dbo.[{table_name}] t JOIN dbo.[{stage}] d ON {condition}"))
                connection.execute(text(f"DROP TABLE dbo.[{stage}]"))
            if len(delta):
                delta.to_sql(
                    table_name,
                    connection,
                    schema="dbo",
                    if_exists="append",
                    index=False,
                    chunksize=1000,
                    dtype=sql_table_dtypes(table_name, delta),
                )
            ensure_raw_indexes(connection, table_name)
            print(
                f"{table_name}: {int(is_new.sum())} new, {int(is_changed.sum())} updated, "
                f"{len(df) - len(delta)} unchanged"
            )
    engine.dispose()


def main(full_refresh=False):
    connection_string = build_connection_string()
    data = extract_csv_files()
    start_date = None if full_refresh else latest_rate_date(connection_string)
    data["exchange_rates"] = fetch_exchange_rates(start_date=start_date or "2016-01-01")
    cleaned = clean_extracted_data(data)
    load_incremental(cleaned, connection_string, full_refresh)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--full-refresh", action="store_true")
    main(parser.parse_args().full_refresh)