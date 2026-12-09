import html
import os

from airflow.providers.smtp.hooks.smtp import SmtpHook

try:
    from airflow.sdk import Variable
except ImportError:
    from airflow.models import Variable

UI_URL = os.environ.get("AIRFLOW_UI_URL", "http://localhost:8080")
PIPELINE_TASKS = [
    "check_files",
    "extract_clean_load",
    "dbt_deps",
    "dbt_run",
    "dbt_test",
    "dbt_run_reports",
]


def recipients():
    try:
        value = Variable.get("alert_email_to")
    except Exception:
        value = ""
    return [item.strip() for item in str(value).split(",") if item.strip()]


def send_email(subject, html_content):
    to = recipients()
    if not to:
        print("alerts: variable alert_email_to is empty, email skipped")
        return False
    try:
        with SmtpHook(smtp_conn_id="smtp_default") as hook:
            hook.send_email_smtp(to=to, subject=subject, html_content=html_content)
    except Exception as exc:
        print(f"alerts: could not send email: {type(exc).__name__}: {exc}")
        return False
    return True


def task_states(context):
    ti = context["ti"]
    try:
        states = ti.get_task_states(dag_id=ti.dag_id, task_ids=PIPELINE_TASKS, run_ids=[ti.run_id])
        return {task_id: str(state) for task_id, state in states.get(ti.run_id, {}).items()}
    except Exception:
        pass
    try:
        return {item.task_id: str(item.state) for item in context["dag_run"].get_task_instances()}
    except Exception:
        return {}


def last_output(ti, task_id):
    try:
        value = ti.xcom_pull(task_ids=task_id)
    except Exception:
        value = None
    return "" if value is None else str(value)[:300]


def build_email(context, outcome):
    ti = context["ti"]
    states = task_states(context)
    when = context.get("logical_date") or context.get("data_interval_start")
    info = [
        ("DAG", ti.dag_id),
        ("Run", ti.run_id),
        ("Date", when.isoformat() if when else "n/a"),
        ("Result", outcome),
        ("Link", f"{UI_URL}/dags/{ti.dag_id}/runs/{ti.run_id}"),
    ]
    info_rows = "".join(
        f"<tr><td><b>{html.escape(key)}</b></td><td>{html.escape(str(value))}</td></tr>"
        for key, value in info
    )
    task_rows = "".join(
        f"<tr><td>{html.escape(task_id)}</td>"
        f"<td>{html.escape(states.get(task_id, 'unknown'))}</td>"
        f"<td>{html.escape(last_output(ti, task_id))}</td></tr>"
        for task_id in PIPELINE_TASKS
    )
    failed = [task_id for task_id in PIPELINE_TASKS if states.get(task_id) == "failed"]
    note = ""
    if outcome == "FAILED":
        first = failed[0] if failed else "see the run link"
        note = (
            f"<p><b>First failed task:</b> {html.escape(first)}. "
            "Open the link and check that task's log for the exact error.</p>"
        )
    body = (
        f"<table cellpadding='6'>{info_rows}</table>{note}"
        "<h4>Task summary</h4>"
        "<table border='1' cellpadding='6' style='border-collapse:collapse'>"
        "<tr><th>Task</th><th>State</th><th>Last output</th></tr>"
        f"{task_rows}</table>"
    )
    return f"[Airflow] {ti.dag_id}: {outcome}", body


def email_success(**context):
    subject, body = build_email(context, "SUCCESS")
    send_email(subject, body)


def email_failure(**context):
    subject, body = build_email(context, "FAILED")
    send_email(subject, body)