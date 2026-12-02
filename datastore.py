"""Where the assistant's data lives.

Policies and tickets: Cloud Storage (EDHR_BUCKET).
Employee records:     BigQuery (EDHR_DATASET), table "employees".
With neither set, everything is read from the local data/ folder (practice only).
"""
import csv
import io
import os

from config import BUCKET, DATASET, PROJECT

_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_gcs = None
_bq = None


def _bucket():
    global _gcs
    from google.cloud import storage
    if _gcs is None:
        _gcs = storage.Client(project=PROJECT)
    return _gcs.bucket(BUCKET)


def list_files(prefix: str) -> list[str]:
    """Names of files under a folder such as 'policies/'."""
    if BUCKET:
        return sorted(b.name[len("data/"):] for b in _bucket().list_blobs(prefix="data/" + prefix)
                      if not b.name.endswith("/"))
    folder = os.path.join(_LOCAL, prefix)
    return sorted(prefix + f for f in os.listdir(folder)) if os.path.isdir(folder) else []


def read_text(path: str) -> str:
    """Contents of one file, for example 'tickets/ticket_5103.txt'."""
    if BUCKET:
        return _bucket().blob("data/" + path).download_as_text()
    with open(os.path.join(_LOCAL, path), encoding="utf-8") as fh:
        return fh.read()


def query_employees(sql: str, params: dict) -> list[dict]:
    """Run a SQL query against the employees table and return the rows.

    Write the table as {table} in the SQL and pass values as @parameters, never by pasting
    user text into the SQL. Example:
        query_employees("SELECT full_name FROM {table} WHERE employee_id = @id", {"id": "EMP-20001"})
    """
    if DATASET:
        global _bq
        from google.cloud import bigquery
        if _bq is None:
            _bq = bigquery.Client(project=PROJECT)
        job_config = bigquery.QueryJobConfig(query_parameters=[
            bigquery.ScalarQueryParameter(name, "STRING", value) for name, value in params.items()])
        sql = sql.format(table=f"`{PROJECT}.{DATASET}.employees`")
        return [dict(row.items()) for row in _bq.query(sql, job_config=job_config).result()]
    return _local_query(sql, params)


def _local_query(sql: str, params: dict) -> list[dict]:
    """Tiny stand-in for BigQuery so the practice mode works. Supports only the starter queries."""
    rows = list(csv.DictReader(io.StringIO(read_text("records/employees.csv"))))
    if "@id" in sql:
        rows = [r for r in rows if r["employee_id"].upper() == params["id"].upper()]
    if "@pattern" in sql:
        needle = params["pattern"].strip("%").lower()
        rows = [r for r in rows if needle in r["full_name"].lower()]
    select = sql.split("SELECT", 1)[1].split("FROM", 1)[0].strip()
    if select != "*":
        cols = [c.strip() for c in select.split(",")]
        rows = [{c: r[c] for c in cols} for r in rows]
    return rows
