import argparse
import subprocess
from pathlib import Path

from dotenv import load_dotenv

from src.loading.clean_and_load import main as extract_clean_load

DBT_DIR = Path(__file__).parent / "dbt_project"


def run_dbt(*args):
    subprocess.run(["dbt", *args, "--profiles-dir", str(DBT_DIR)], cwd=DBT_DIR, check=True)


def main(skip_load=False, full_refresh=False):
    load_dotenv()
    if not skip_load:
        extract_clean_load(full_refresh=full_refresh)
    refresh = ["--full-refresh"] if full_refresh else []
    run_dbt("deps")
    run_dbt("run", "--select", "staging", "marts", *refresh)
    run_dbt("test")
    run_dbt("run", "--select", "reports")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-load", action="store_true")
    parser.add_argument("--full-refresh", action="store_true")
    args = parser.parse_args()
    main(args.skip_load, args.full_refresh)