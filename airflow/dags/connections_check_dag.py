from datetime import datetime

from airflow import DAG
from airflow.providers.smtp.operators.smtp import EmailOperator

try:
    from airflow.providers.standard.operators.bash import BashOperator
except ImportError:
    from airflow.operators.bash import BashOperator

INCLUDE_DIR = "/usr/local/airflow/include"
VENV_BIN = "/usr/local/airflow/pipeline_venv/bin"

DB_ENV = {
    "DB_SERVER": "{{ conn.mssql_olist.host }}",
    "DB_PORT": "{{ conn.mssql_olist.port }}",
    "DB_NAME": "{{ conn.mssql_olist.schema }}",
    "DB_USER": "{{ conn.mssql_olist.login }}",
    "DB_PASSWORD": "{{ conn.mssql_olist.password }}",
}

with DAG(
    dag_id="connections_check",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    tags=["maintenance"],
) as dag:
    check_database = BashOperator(
        task_id="check_database",
        bash_command=f"cd {INCLUDE_DIR} && {VENV_BIN}/python -m src.check_db",
        env=DB_ENV,
        append_env=True,
    )
    check_files = BashOperator(
        task_id="check_files",
        bash_command="ls -l {{ conn.fs_olist_raw.extra_dejson.path }}",
    )
    check_email = EmailOperator(
        task_id="check_email",
        conn_id="smtp_default",
        to="{{ var.value.alert_email_to }}",
        subject="[Airflow] connections_check",
        html_content="<p>The SMTP connection works.</p>",
    )