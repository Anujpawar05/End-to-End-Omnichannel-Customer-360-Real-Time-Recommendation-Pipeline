FROM apache/airflow@sha256:818f94affc5bd7ce0be0cc04f2ace09aa8382e65190a73a08881229ff32700cb

USER airflow

COPY requirements-dbt.lock /tmp/requirements-dbt.lock

RUN python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir -r /tmp/requirements-dbt.lock \
    && /home/airflow/dbt-venv/bin/pip check
