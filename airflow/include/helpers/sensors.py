import time
from pathlib import Path

DEFAULT_RAW_PATH = "/usr/local/airflow/include/data/raw"

REQUIRED_FILES = [
    "olist_orders_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]


def files_ready(base_path=None, min_age_seconds=30):
    folder = Path(base_path or DEFAULT_RAW_PATH)
    missing = [name for name in REQUIRED_FILES if not (folder / name).is_file()]
    if missing:
        print(f"waiting for {len(missing)} file(s) in {folder}: {', '.join(missing)}")
        return False

    empty = [name for name in REQUIRED_FILES if (folder / name).stat().st_size == 0]
    if empty:
        print(f"empty file(s): {', '.join(empty)}")
        return False

    now = time.time()
    too_new = [
        name for name in REQUIRED_FILES if 0 <= now - (folder / name).stat().st_mtime < min_age_seconds
    ]
    if too_new:
        print(f"file(s) still being written: {', '.join(too_new)}")
        return False

    print(f"all {len(REQUIRED_FILES)} files are ready in {folder}")
    return True