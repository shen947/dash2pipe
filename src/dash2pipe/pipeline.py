"""Blueprint -> schema, safe-SQL validation, seeded synthetic data and a standalone build script."""

from __future__ import annotations

import inspect
import json
import re
from pathlib import Path

import duckdb

from . import gen_core
from .models import Blueprint, Table
from .render import _split_ref

ROW_CAP = 100_000
TYPE_SQL = {"int": "BIGINT", "float": "DOUBLE", "text": "VARCHAR", "date": "DATE", "bool": "BOOLEAN"}
SANDBOX = {"enable_external_access": False}


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def build_schema_sql(bp: Blueprint) -> str:
    return "\n".join(s + ";" for s in _schema_statements(bp))


def _schema_statements(bp: Blueprint) -> list[str]:
    statements = []
    for table in bp.tables:
        cols = ", ".join(f"{_q(c.name)} {TYPE_SQL[c.type]}" for c in table.columns)
        statements.append(f"CREATE TABLE {_q(table.name)} ({cols})")
    return statements


# ---- SQL safety -------------------------------------------------------------------------


def _single_select_error(sql: str) -> str | None:
    text = sql.strip().rstrip(";").strip()
    if not text:
        return "empty SQL"
    if ";" in text:
        return "only a single statement is allowed"
    if not re.match(r"(?is)^(select|with)\b", text):
        return "only SELECT queries are allowed"
    return None


def _first_line(exc: Exception) -> str:
    return str(exc).strip().splitlines()[0][:200]


def validate_metric_sql(bp: Blueprint) -> dict[str, str | None]:
    """Map each metric name to an error message, or None if its SQL binds to the model.

    The SQL comes from a language model, so it is treated as untrusted: only one SELECT,
    and it is only ever EXPLAINed on an empty in-memory database with file access off.
    """
    con = duckdb.connect(":memory:", config=SANDBOX)
    result: dict[str, str | None] = {}
    try:
        try:
            for statement in _schema_statements(bp):
                con.execute(statement)
        except duckdb.Error as exc:
            return {m.name: f"data model could not be created: {_first_line(exc)}" for m in bp.metrics}
        for metric in bp.metrics:
            error = _single_select_error(metric.sql)
            if error is None:
                try:
                    con.execute("EXPLAIN " + metric.sql.strip().rstrip(";"))
                except duckdb.Error as exc:
                    error = _first_line(exc)
            result[metric.name] = error
    finally:
        con.close()
    return result


# ---- seeding plan -----------------------------------------------------------------------


def _fk_map(bp: Blueprint) -> dict[tuple[str, str], tuple[str, str]]:
    """(table, column) -> (referenced table, referenced column), from the joins."""
    tables = {t.name: t for t in bp.tables}

    def has(ref: tuple[str, str]) -> bool:
        table = tables.get(ref[0])
        return table is not None and any(c.name == ref[1] for c in table.columns)

    fks: dict[tuple[str, str], tuple[str, str]] = {}
    for join in bp.joins:
        left, right = _split_ref(join.left), _split_ref(join.right)
        if not left or not right or left[0] == right[0] or not has(left) or not has(right):
            continue
        if tables[right[0]].kind == "fact" and tables[left[0]].kind != "fact":
            left, right = right, left  # the fact side holds the foreign key
        fks.setdefault(left, right)
    return fks


def _plan(bp: Blueprint, fact_rows: int = 1000, dim_rows: int = 20):
    """Decide which metrics the synthetic data will reproduce.

    v1 rule: unfiltered counts of 1..ROW_CAP rows, and unfiltered sum / avg metrics on a
    numeric, non-key, non-foreign-key column. When two metrics on the same column imply
    different totals (within 0.5%), the first one wins; consistent ones (a sum, an average
    and a count that agree) are all reproduced.
    """
    tables = {t.name: t for t in bp.tables}
    fks = _fk_map(bp)
    rows: dict[str, int] = {}
    seeded: set[str] = set()

    def usable(metric):
        return (not (metric.filters and metric.filters.strip()) and metric.observed is not None
                and metric.observed.value is not None and metric.table in tables)

    for metric in bp.metrics:  # pass 1: row counts
        if metric.aggregation == "count" and usable(metric):
            value = metric.observed.value
            if not 1 <= round(value) <= ROW_CAP:
                continue
            n = int(round(value))
            if rows.get(metric.table, n) != n:
                continue
            rows[metric.table] = n
            seeded.add(metric.name)

    def row_count(name: str) -> int:
        return rows.get(name) or (fact_rows if tables[name].kind == "fact" else dim_rows)

    sums: dict[tuple[str, str], float] = {}
    for metric in bp.metrics:  # pass 2: sums and averages
        if metric.aggregation not in ("sum", "avg") or not usable(metric):
            continue
        table = tables[metric.table]
        col = next((c for c in table.columns if c.name == metric.column), None)
        if col is None or col.type not in ("int", "float") or col.role == "key":
            continue
        key = (table.name, col.name)
        if key in fks:
            continue
        value = metric.observed.value
        implied = value * row_count(table.name) if metric.aggregation == "avg" else value
        if key in sums and abs(implied - sums[key]) > 0.005 * abs(sums[key]):
            continue
        sums.setdefault(key, implied)
        seeded.add(metric.name)
    return sums, rows, seeded, fks


def seeded_metrics(bp: Blueprint) -> set[str]:
    """Names of metrics whose on-screen number the synthetic data is built to reproduce."""
    return _plan(bp)[2]


def _generation_order(tables: list[Table], fks) -> list[Table]:
    deps = {t.name: {fks[(t.name, c.name)][0] for c in t.columns if (t.name, c.name) in fks} - {t.name}
            for t in tables}
    order: list[Table] = []
    remaining = list(tables)
    while remaining:
        done = {t.name for t in order}
        ready = [t for t in remaining if deps[t.name] <= done] or [remaining[0]]  # break cycles
        order.append(ready[0])
        remaining.remove(ready[0])
    return order


def make_spec(bp: Blueprint, seed: int = 42, fact_rows: int = 1000, dim_rows: int = 20) -> dict:
    sums, rows, _, fks = _plan(bp, fact_rows, dim_rows)
    spec_tables = []
    for table in _generation_order(bp.tables, fks):
        n = rows.get(table.name) or (fact_rows if table.kind == "fact" else dim_rows)
        columns = []
        for col in table.columns:
            key = (table.name, col.name)
            scale = None
            if key in sums:
                scale = sums[key]
            columns.append({
                "name": col.name, "type": col.type, "role": col.role,
                "fk": list(fks[key]) if key in fks else None,
                "scale_sum": scale,
            })
        spec_tables.append({"name": table.name, "rows": n, "columns": columns})
    return {"seed": seed, "schema": _schema_statements(bp), "tables": spec_tables}


def generate_database(bp: Blueprint, db_path: Path, seed: int = 42, fact_rows: int = 1000,
                      dim_rows: int = 20) -> None:
    gen_core.build_database(make_spec(bp, seed, fact_rows, dim_rows), str(db_path))


BUILD_HEADER = '''"""Rebuild the synthetic DuckDB database for this blueprint.

Run:  pip install duckdb && python build.py [output.duckdb]

The data is made up. It is seeded so the numbers visible in the original screenshot can be
reproduced. It says nothing about any real system.
"""
'''

BUILD_FOOTER = '''

if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.duckdb")
    build_database(json.loads(SPEC_JSON), target)
    print(f"Built {target}")
'''


def write_pipeline(bp: Blueprint, out_dir: Path, seed: int = 42) -> None:
    """Write pipeline/schema.sql, pipeline/build.py (standalone) and pipeline/data.duckdb."""
    folder = Path(out_dir) / "pipeline"
    folder.mkdir(parents=True, exist_ok=True)
    spec = make_spec(bp, seed)
    (folder / "schema.sql").write_text(build_schema_sql(bp) + "\n", encoding="utf-8")
    script = (
        BUILD_HEADER
        + "import json\n"
        + inspect.getsource(gen_core).split('"""', 2)[2].lstrip("\n")  # drop gen_core's own docstring
        + f"\n\nSPEC_JSON = {json.dumps(json.dumps(spec))}\n"
        + BUILD_FOOTER
    )
    (folder / "build.py").write_text(script, encoding="utf-8")
    gen_core.build_database(spec, str(folder / "data.duckdb"))
