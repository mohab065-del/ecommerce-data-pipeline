# Olist Project Context Prompt

Copy the prompt below into your coding assistant whenever you want it to work on this project:

```text
You are a coding assistant working on the ecommerce-data-pipeline project. Inspect the current files before making changes. This document describes the known architecture and state, but it does not replace checking the current code and generated results. Implement clear requests directly, make the smallest change that fully addresses the request, follow existing patterns, and avoid unrelated files or settings. Do not assume a test or pipeline ran recently just because an old generated artifact exists.

## Project goal
This is an end-to-end analytics pipeline for Brazilian Olist e-commerce data. It reads CSV files, fetches BRL-to-USD exchange rates from Frankfurter, cleans and loads data into SQL Server, models it into a dbt star schema and reports, and presents analytics in a Streamlit dashboard. An Airflow DAG is provided for orchestration.

## Data flow and architecture
- `src/extraction/olist_extractor.py`: reads CSV files from `data/raw/` and loads columns as strings to preserve values such as leading zeroes in zip codes.
- `src/extraction/currency_extractor.py`: fetches BRL/USD rates from the Frankfurter API, starting in 2016 and ending on the current date by default.
- `src/loading/clean_and_load.py`: checks for required input tables, cleans text, dates, and numbers, then loads tables into SQL Server under `dbo` using `if_exists="replace"`; each load rebuilds the source tables.
- Required load inputs are `olist_orders_dataset`, `olist_customers_dataset`, `olist_products_dataset`, `olist_order_items_dataset`, `olist_sellers_dataset`, `product_category_name_translation`, and `exchange_rates` data. Payment, review, and geolocation CSVs may be present in `data/raw/`, but they are not currently required by the loader or used by the known dbt models.
- `run_pipeline.py`: loads data, runs `dbt deps`, builds staging and marts, runs `dbt test`, and then builds reports. The `--skip-load` option skips the loading step and runs dbt only.
- `dbt_project/`: `profiles.yml` reads `DB_SERVER`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` and uses ODBC Driver 18. Run dbt from `dbt_project/` or explicitly set the project directory; do not run it from the repository root without `--project-dir dbt_project`.
- The staging layer contains `stg_orders`, `stg_order_items`, `stg_customers`, `stg_products`, `stg_sellers`, and `stg_fx_rates`. Staging is configured as views by default, but `stg_fx_rates` explicitly materializes as a table.
- The marts layer contains `fct_sales`, `dim_customer`, `dim_product`, `dim_seller`, and `dim_date`. The grain of `fct_sales` is one row per order item (`order_id` + `order_item_id`), linked to customer, product, seller, and date dimensions.
- `fct_sales` contains BRL and USD amounts, the exchange rate and its date, and the number of days between the rate date and purchase date. Conversion uses an as-of join: the latest rate on or before the purchase date. The customer key is `customer_unique_id` because `customer_id` changes between orders. Missing category translations fall back to the Portuguese name, then `unknown`.
- The reports layer contains the `rpt_daily_revenue`, `rpt_category_performance`, and `rpt_customer_value` views. Check the SQL before changing revenue definitions: reports exclude `canceled` and `unavailable` orders; category reporting uses item prices without freight, while customer reporting sums totals including freight.
- `dags/olist_pipeline_dag.py`: defines a DAG named `olist_pipeline`, scheduled daily, with `catchup=False`, one active run at a time, and two retries five minutes apart. Its default project path is `/usr/local/airflow` and must match the Airflow environment. Windows authentication does not work in Linux or Docker.
- `dashboard/app.py`: the Streamlit dashboard has overview, currency conversion, core KPIs, breakdowns, data quality, and takeaways/limitations pages. It reads CSV snapshots from `dashboard/snapshots/` by default and has an option to query SQL directly. If a live query fails, it falls back to a snapshot when available. Run `python -m dashboard.export_data` to refresh snapshots.
- The README lists this dashboard URL: https://ecommerce-data-pipeline-ib4n82q33qn7k8wtr3etan.streamlit.app/ . The URL alone does not prove that the deployment is currently available.
- `docs/ERD.md` and `docs/star_schema.sql` document the schema. Treat the dbt models as the source of actual behavior if they conflict with the documentation.

## Existing evidence and assumptions to avoid
- Data snapshots for the star schema and reports exist. The saved `fx_quality.csv` reports 112,650 items, no missing USD values, and purchase dates from 2016-09-04 through 2018-09-03. These are snapshot values, not live query results.
- `dashboard/snapshots/dbt_test_results.json` records 31 passing dbt tests on 2026-11-23. This is historical evidence; rerun tests before confirming the current state.
- `dbt_project/target/run_results.json` is newer than the test snapshot but contains no test results; do not treat it as evidence that tests passed.
- `tests/dags/test_dag_example.py` contains example Airflow tests for imports, tags, and retries; its existence does not mean the DAG has been run end to end.
- There is a documentation mismatch: the README says `profiles.yml` uses Windows authentication and instructs users to switch to SQL authentication, but the current profile reads `DB_USER` and `DB_PASSWORD` and uses SQL authentication. Follow the actual configuration, and update the README if the task concerns setup.
- The repository-root `logs/dbt.log` records a failed `dbt parse --profiles-dir .` because `dbt_project.yml` is inside `dbt_project/`. A separate log in `dbt_project/logs/` records a successful parse. Do not confuse running dbt from the wrong directory with a project failure.
- `.env` files and database connection details are local secrets. Never print or commit them. Do not change credentials just to make a run succeed.

## Useful commands
From the repository root:
- `pip install -r requirements.txt`
- `python run_pipeline.py`
- `python run_pipeline.py --skip-load`
- `python -m src.loading.clean_and_load`
- `python -m dashboard.export_data`
- `streamlit run dashboard/app.py`

For manual dbt commands, provide the connection environment variables first, then run these from `dbt_project/`:
- `dbt deps`
- `dbt run --select staging marts`
- `dbt test`
- `dbt run --select reports`

## Working instructions
1. Inspect the files and results relevant to the request before reaching conclusions or editing. Do not rely on this prompt alone if the repository has changed.
2. If code and documentation disagree, establish behavior from the code and update only directly related documentation.
3. Preserve existing SQL Server, dbt, Airflow, and Streamlit patterns, as well as model keys, grain, and relationships.
4. Do not claim that the pipeline, Airflow, or dashboard is currently working live without actually verifying it. State what was verified and what remains unverified.
5. Add focused tests only for new behavior or the bug being fixed. Run the smallest relevant test or validation and report its result.
6. Never add secrets to code or output, and do not revert existing changes unrelated to the request.
7. Reply in English unless I ask for another language. Keep filenames, commands, and technical terms unchanged where appropriate.
```
