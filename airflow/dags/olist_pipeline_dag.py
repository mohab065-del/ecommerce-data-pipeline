from datetime import datetime, timedelta

from airflow import DAG

from include.helpers.alerts import email_failure, email_success
from include.helpers.sensors import files_ready

try:
    from airflow.providers.standard.operators.bash import BashOperator
    from airflow.providers.standard.operators.python import PythonOperator
    from airflow.providers.standard.sensors.python import PythonSensor
except ImportError:
    from airflow.operators.bash import BashOperator
    from airflow.operators.python import PythonOperator
    from airflow.sensors.python import PythonSensor

INCLUDE_DIR = "/usr/local/airflow/include"
DBT_DIR = f"{INCLUDE_DIR}/dbt_project"
VENV_BIN = "/usr/local/airflow/pipeline_venv/bin"
DBT = f"cd {DBT_DIR} && {VENV_BIN}/dbt"
DBT_FLAGS = f"--profiles-dir {DBT_DIR} --target docker"

DB_ENV = {
    "DB_SERVER": "{{ conn.mssql_olist.host }}",
    "DB_NAME": "{{ conn.mssql_olist.schema }}",
    "DB_USER": "{{ conn.mssql_olist.login }}",
    "DB_PASSWORD": "{{ conn.mssql_olist.password }}",
}

with DAG(
    dag_id="olist_pipeline",
    start_date=datetime(2024, 1, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
        "execution_timeout": timedelta(minutes=180),
    },
    tags=["olist", "dbt"],
) as dag:
    check_files = PythonSensor(
        task_id="check_files",
        python_callable=files_ready,
        op_kwargs={"base_path": "{{ conn.fs_olist_raw.extra_dejson.path }}"},
        mode="reschedule",
        poke_interval=60,
        timeout=30 * 60,
        retries=0,
        trigger_rule="all_success",
    )
    extract_clean_load = BashOperator(
        task_id="extract_clean_load",
        bash_command=f"cd {INCLUDE_DIR} && {VENV_BIN}/python -m src.loading.clean_and_load",
        env=DB_ENV,
        append_env=True,
        trigger_rule="all_success",
    )
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command=f"{DBT} deps {DBT_FLAGS}",
        env=DB_ENV,
        append_env=True,
        trigger_rule="all_success",
    )
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"{DBT} run --select staging marts {DBT_FLAGS}",
        env=DB_ENV,
        append_env=True,
        trigger_rule="all_success",
    )
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"{DBT} test {DBT_FLAGS}",
        env=DB_ENV,
        append_env=True,
        trigger_rule="all_success",
    )
    dbt_run_reports = BashOperator(
        task_id="dbt_run_reports",
        bash_command=f"{DBT} run --select reports {DBT_FLAGS}",
        env=DB_ENV,
        append_env=True,
        trigger_rule="all_success",
    )
    notify_success = PythonOperator(
        task_id="email_success",
        python_callable=email_success,
        trigger_rule="all_success",
        retries=0,
    )
    notify_failure = PythonOperator(
        task_id="email_failure",
        python_callable=email_failure,
        trigger_rule="one_failed",
        retries=0,
    )

    check_files >> extract_clean_load >> dbt_deps >> dbt_run >> dbt_test >> dbt_run_reports
    dbt_run_reports >> [notify_success, notify_failure]