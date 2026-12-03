"""Rebuild the synthetic DuckDB database for this blueprint.

Run:  pip install duckdb && python build.py [output.duckdb]

The data is made up. It is seeded so the numbers visible in the original screenshot can be
reproduced. It says nothing about any real system.
"""
import json
import csv
import datetime
import os
import random
import tempfile

import duckdb

CATEGORIES = 8


def _quote(name):
    return '"' + name.replace('"', '""') + '"'


def _values(col, n, rng, pool):
    """Generate n values for one column spec."""
    fk = col.get("fk")
    if fk and tuple(fk) in pool and pool[tuple(fk)]:
        source = pool[tuple(fk)]
        return [rng.choice(source) for _ in range(n)]
    kind, role, name = col["type"], col["role"], col["name"]
    if role == "key" and kind == "int":
        return list(range(1, n + 1))
    if role == "key" and kind == "text":
        return [f"{name}_{i}" for i in range(1, n + 1)]
    if kind == "int":
        high = 100 if role == "measure" else 10
        return [rng.randint(1, high) for _ in range(n)]
    if kind == "float":
        return [round(rng.uniform(1, 1000), 2) for _ in range(n)]
    if kind == "date":
        start = datetime.date(2024, 1, 1)
        return [(start + datetime.timedelta(days=rng.randint(0, 365))).isoformat() for _ in range(n)]
    if kind == "bool":
        return [rng.random() < 0.5 for _ in range(n)]
    return [f"{name} {rng.randint(1, CATEGORIES)}" for _ in range(n)]


def _scale(values, target, kind):
    """Rescale numeric values so they sum to ``target`` (exactly for ints)."""
    count = len(values)
    total = sum(values)
    if total == 0:
        scaled = [target / count] * count
    else:
        factor = target / total
        scaled = [v * factor for v in values]
    if kind == "int":
        scaled = [int(round(v)) for v in scaled]
        scaled[-1] += int(round(target)) - sum(scaled)
    else:
        scaled = [round(v, 6) for v in scaled]
        scaled[-1] = round(scaled[-1] + target - sum(scaled), 6)
    return scaled


def _insert(con, table, columns):
    handle, path = tempfile.mkstemp(suffix=".csv")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            for row in zip(*columns):
                writer.writerow([str(v).lower() if isinstance(v, bool) else v for v in row])
        safe_path = path.replace("'", "''")
        con.execute(f"COPY {_quote(table)} FROM '{safe_path}' (FORMAT csv, HEADER false)")
    finally:
        os.remove(path)


def build_database(spec, db_path):
    """Create ``db_path`` from ``spec`` (schema statements + per-table generation plan)."""
    if os.path.exists(db_path):
        os.remove(db_path)
    rng = random.Random(spec["seed"])
    con = duckdb.connect(str(db_path))
    try:
        for statement in spec["schema"]:
            con.execute(statement)
        pool = {}
        for table in spec["tables"]:
            n = table["rows"]
            columns = []
            for col in table["columns"]:
                values = _values(col, n, rng, pool)
                if col.get("scale_sum") is not None:
                    values = _scale(values, col["scale_sum"], col["type"])
                columns.append(values)
                pool[(table["name"], col["name"])] = values
            _insert(con, table["name"], columns)
    finally:
        con.close()


SPEC_JSON = "{\"seed\": 42, \"schema\": [\"CREATE TABLE \\\"subscriptions\\\" (\\\"subscription_id\\\" BIGINT, \\\"customer_id\\\" BIGINT, \\\"plan_id\\\" BIGINT, \\\"started_on\\\" DATE, \\\"mrr\\\" DOUBLE, \\\"churned\\\" BOOLEAN)\", \"CREATE TABLE \\\"customers\\\" (\\\"customer_id\\\" BIGINT, \\\"company\\\" VARCHAR, \\\"country\\\" VARCHAR)\", \"CREATE TABLE \\\"plans\\\" (\\\"plan_id\\\" BIGINT, \\\"name\\\" VARCHAR)\"], \"tables\": [{\"name\": \"customers\", \"rows\": 20, \"columns\": [{\"name\": \"customer_id\", \"type\": \"int\", \"role\": \"key\", \"fk\": null, \"scale_sum\": null}, {\"name\": \"company\", \"type\": \"text\", \"role\": \"dimension\", \"fk\": null, \"scale_sum\": null}, {\"name\": \"country\", \"type\": \"text\", \"role\": \"dimension\", \"fk\": null, \"scale_sum\": null}]}, {\"name\": \"plans\", \"rows\": 20, \"columns\": [{\"name\": \"plan_id\", \"type\": \"int\", \"role\": \"key\", \"fk\": null, \"scale_sum\": null}, {\"name\": \"name\", \"type\": \"text\", \"role\": \"dimension\", \"fk\": null, \"scale_sum\": null}]}, {\"name\": \"subscriptions\", \"rows\": 320, \"columns\": [{\"name\": \"subscription_id\", \"type\": \"int\", \"role\": \"key\", \"fk\": null, \"scale_sum\": null}, {\"name\": \"customer_id\", \"type\": \"int\", \"role\": \"key\", \"fk\": [\"customers\", \"customer_id\"], \"scale_sum\": null}, {\"name\": \"plan_id\", \"type\": \"int\", \"role\": \"key\", \"fk\": [\"plans\", \"plan_id\"], \"scale_sum\": null}, {\"name\": \"started_on\", \"type\": \"date\", \"role\": \"dimension\", \"fk\": null, \"scale_sum\": null}, {\"name\": \"mrr\", \"type\": \"float\", \"role\": \"measure\", \"fk\": null, \"scale_sum\": 480000.0}, {\"name\": \"churned\", \"type\": \"bool\", \"role\": \"dimension\", \"fk\": null, \"scale_sum\": null}]}]}"


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.duckdb")
    build_database(json.loads(SPEC_JSON), target)
    print(f"Built {target}")
