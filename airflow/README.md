# Airflow Orchestration

This Astro project runs the Olist analytics pipeline with Apache Airflow. Its main workflow is defined in [`dags/olist_pipeline_dag.py`](dags/olist_pipeline_dag.py).

## DAG workflow

The `olist_pipeline` DAG runs these tasks in order:

1. Checks that the raw input files are available.
2. Loads and cleans Olist data in SQL Server.
3. Installs dbt packages and builds staging and mart models.
4. Runs dbt data quality tests.
5. Builds the reporting models and sends status notifications.

## Connections

Configure these Airflow connections before running the DAG:

- `mssql_olist`: SQL Server host, database/schema, username, and password.
- `fs_olist_raw`: the filesystem location containing the required Olist CSV files. The path is read from the connection's `path` extra.

The Airflow dbt profile uses the `docker` target and SQL authentication. Do not put database credentials in source files or commit local connection overrides.

## Run locally

Install Docker Desktop and the [Astro CLI](https://www.astronomer.io/docs/astro/cli/install-cli), then run these commands from this directory:

```powershell
astro dev start
```

The Airflow UI is available at [http://localhost:8080](http://localhost:8080). Stop the local environment with:

```powershell
astro dev stop
```

See the [repository README](../README.md) for local pipeline and dashboard instructions.
