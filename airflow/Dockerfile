FROM astrocrpublic.azurecr.io/runtime:3.4-1

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl gnupg2 apt-transport-https unixodbc-dev \
    && . /etc/os-release \
    && if [ "${VERSION_ID}" = "12" ]; then KEY=microsoft.asc; else KEY=microsoft-2025.asc; fi \
    && curl -fsSL https://packages.microsoft.com/keys/${KEY} | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/${VERSION_ID}/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER astro
RUN python -m venv /usr/local/airflow/pipeline_venv \
    && /usr/local/airflow/pipeline_venv/bin/pip install --no-cache-dir pandas requests sqlalchemy pyodbc python-dotenv dbt-core dbt-sqlserver