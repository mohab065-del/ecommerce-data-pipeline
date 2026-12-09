# Olist E-Commerce Data Pipeline

An end-to-end analytics project built around the Brazilian Olist e-commerce dataset. It combines source CSVs with BRL/USD exchange rates, loads and transforms the data in SQL Server, builds a dbt star schema, and presents the resulting metrics in a Streamlit dashboard. An Airflow DAG orchestrates the pipeline.

[Open the Streamlit dashboard](https://ecommerce-data-pipeline-ib4n82q33qn7k8wtr3etan.streamlit.app/)

## What the project does

- Extracts Olist CSV files and daily BRL-to-USD rates from the [Frankfurter API](https://www.frankfurter.dev/).
- Cleans source data and loads it into SQL Server.
- Uses dbt to create staging models, dimensional marts, reporting views, and data quality tests.
- Orchestrates extraction, loading, dbt builds, and tests with Apache Airflow.
- Provides a Streamlit dashboard that can use saved CSV snapshots or query SQL Server directly.

## Architecture

```text
Olist CSV files ─────────┐
                         ├─> Extract and load ─> SQL Server (dbo)
Frankfurter rates ───────┘                            │
                                                     ▼
                                      dbt staging -> marts -> reports
                                                     │
                              ┌──────────────────────┴────────────────────┐
                              ▼                                           ▼
                    Streamlit dashboard                          Airflow DAG
```

## Data model

The `fct_sales` fact table has one row per order item (`order_id` + `order_item_id`) and connects to customer, product, seller, and date dimensions. BRL amounts are converted using the latest available exchange rate on or before the order date; `fx_gap_days` records the rate's age.

Reporting views: `reports.rpt_daily_revenue`, `reports.rpt_category_performance`, and `reports.rpt_customer_value`.

- [Entity relationship diagram](docs/ERD.md)
- [SQL Server star schema DDL](docs/star_schema.sql)

## Repository layout

```text
airflow/
  dags/                         Airflow DAGs
  include/
    data/raw/                   Olist CSV inputs (not committed)
    dbt_project/                dbt models, tests, and macros
    src/                        Extraction and SQL Server loading code
    run_pipeline.py             End-to-end local pipeline runner
dashboard/
  app.py                        Streamlit dashboard
  export_data.py                Refreshes dashboard snapshots from SQL Server
  snapshots/                    Saved report and quality CSVs
docs/                           Data model documentation
```

## Run the pipeline locally

### Prerequisites

- Python 3.10 or later
- SQL Server and Microsoft ODBC Driver 18 for SQL Server
- Olist CSV files
- Internet access to retrieve exchange rates from the Frankfurter API

### Install and configure

From the repository root, install the pipeline dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then set `DB_SERVER` and `DB_NAME` for your SQL Server. In PowerShell:

```powershell
Copy-Item .env.example .env
```

The local loader and dbt `prod` profile use Windows integrated authentication. Keep `.env` private; it is excluded from Git.

Place the Olist CSV files in `airflow/include/data/raw/`. The loader requires the orders, customers, products, order items, sellers, and category translation files. Exchange rates are fetched during the run.

### Execute

Run commands from the pipeline directory so source and data paths resolve correctly:

```powershell
Set-Location airflow\include
python run_pipeline.py
```

If source tables are already loaded, skip the loading step:

```powershell
python run_pipeline.py --skip-load
```

To force a full rebuild of dbt models:

```powershell
python run_pipeline.py --full-refresh
```

The runner loads `.env`, then runs `dbt deps`, builds staging and marts, runs tests, and builds reports.

## Dashboard

Install dashboard dependencies and start Streamlit from the repository root:

```powershell
python -m pip install -r dashboard\requirements.txt
streamlit run dashboard\app.py
```

The dashboard uses the checked-in snapshots by default. For live SQL queries or snapshot exports, also install the pipeline dependencies from `requirements.txt` and configure the database connection. Refresh snapshots from the repository root after building the reporting models:

```powershell
python -m dashboard.export_data
```

Review generated CSV changes before committing; snapshots are data outputs, not proof of a current live pipeline run.

## Airflow

The DAG is in `airflow/dags/olist_pipeline_dag.py`. It checks for input files, loads the source data, builds dbt models, runs tests, then builds reports. The Docker profile uses SQL authentication; configure the `mssql_olist` database connection and `fs_olist_raw` file-system connection in Airflow. See [airflow/README.md](airflow/README.md) for local setup notes.

## Data quality

dbt tests validate model keys, fact-to-dimension relationships, and exchange-rate age. Missing USD values and rates more than seven days old are configured as warnings.

## Team

- Mohab Hany Aziz
- Rawda Sherif
- Rawan Sherif