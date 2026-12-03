import hashlib
import subprocess
import sys

import duckdb
import pytest

from dash2pipe.models import Column, Table
from dash2pipe.pipeline import (
    build_schema_sql,
    generate_database,
    seeded_metrics,
    validate_metric_sql,
    write_pipeline,
)
from conftest import metric


def run_sql(db_path, sql):
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(sql).fetchone()[0]
    finally:
        con.close()


def data_hash(db_path):
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        digest = hashlib.sha256()
        for (table,) in con.execute("SELECT table_name FROM information_schema.tables ORDER BY 1").fetchall():
            digest.update(repr(con.execute(f'SELECT * FROM "{table}" ORDER BY ALL').fetchall()).encode())
        return digest.hexdigest()
    finally:
        con.close()


def test_schema_creates_all_tables(bp):
    con = duckdb.connect(":memory:")
    con.execute(build_schema_sql(bp))
    names = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    assert names == {"sales", "regions"}


def test_odd_identifiers_are_quoted_not_executed(tmp_path, bp):
    bp.tables[1] = Table(
        name='order "items"; DROP TABLE sales',
        kind="dim",
        columns=[Column(name="select", type="int", role="key")],
    )
    bp.joins = []
    generate_database(bp, tmp_path / "x.duckdb")
    assert run_sql(tmp_path / "x.duckdb", "SELECT COUNT(*) FROM sales") == 1500  # fixture count metric


def test_invalid_sql_is_reported_not_raised(bp):
    bp.metrics.append(metric("Broken", sql="SELECT SUM(missing_col) FROM sales"))
    result = validate_metric_sql(bp)
    assert result["Total Sales"] is None and result["Order Count"] is None
    assert result["Broken"]


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE sales",
        "SELECT 1; SELECT 2",
        "SELECT * FROM read_csv('/etc/passwd')",
        "COPY sales TO '/tmp/x.csv'",
        "",
    ],
)
def test_only_a_single_safe_select_is_allowed(bp, sql):
    bp.metrics = [metric("Evil", sql=sql)]
    assert validate_metric_sql(bp)["Evil"]


def test_sum_metric_matches_observed(bp, tmp_path):
    generate_database(bp, tmp_path / "d.duckdb")
    total = run_sql(tmp_path / "d.duckdb", "SELECT SUM(amount) FROM sales")
    assert total == pytest.approx(1_200_000, rel=0.01)


def test_count_metric_matches_observed(bp, tmp_path):
    generate_database(bp, tmp_path / "d.duckdb")
    assert run_sql(tmp_path / "d.duckdb", "SELECT COUNT(*) FROM sales") == 1500


def test_avg_metric_matches_observed(bp, tmp_path):
    bp.metrics = [metric("Avg Order", "avg", "amount", "SELECT AVG(amount) FROM sales", "AED 800", 800.0)]
    generate_database(bp, tmp_path / "d.duckdb")
    assert run_sql(tmp_path / "d.duckdb", "SELECT AVG(amount) FROM sales") == pytest.approx(800, rel=0.01)


def test_seeded_metrics_rules(bp):
    bp.metrics = [
        metric("A"),
        metric("B", observed="9.9M", value=9_900_000.0),  # same column, different value
        metric("C", filters="region = 'UAE'"),  # filtered
        metric("D", observed=None),  # no number on screen
        metric("E", "ratio", None, "SELECT 1", "12%", 12.0),  # not a seedable aggregation
        metric("F", column="order_id"),  # key column
        metric("G", "count", None, "SELECT COUNT(*) FROM sales", "10,000,000", 10_000_000.0),  # over cap
    ]
    assert seeded_metrics(bp) == {"A"}


def test_conflicting_metrics_only_first_seeded(bp):
    bp.metrics = [metric("First"), metric("Second", observed="2M", value=2_000_000.0)]
    assert seeded_metrics(bp) == {"First"}


def test_consistent_sum_avg_and_count_are_all_reproduced(bp, tmp_path):
    bp.metrics = [
        metric("Sales"),
        metric("Orders", "count", None, "SELECT COUNT(*) FROM sales", "1,500", 1500.0),
        metric("AOV", "avg", "amount", "SELECT AVG(amount) FROM sales", "AED 800", 800.0),
        metric("Wrong AOV", "avg", "amount", "SELECT AVG(amount) FROM sales", "AED 950", 950.0),
    ]
    assert seeded_metrics(bp) == {"Sales", "Orders", "AOV"}
    generate_database(bp, tmp_path / "d.duckdb")
    assert run_sql(tmp_path / "d.duckdb", "SELECT AVG(amount) FROM sales") == pytest.approx(800, rel=0.01)


def test_count_listed_after_avg_still_sets_the_row_count(bp, tmp_path):
    bp.metrics = [
        metric("AOV", "avg", "amount", "SELECT AVG(amount) FROM sales", "AED 800", 800.0),
        metric("Orders", "count", None, "SELECT COUNT(*) FROM sales", "1,500", 1500.0),
    ]
    generate_database(bp, tmp_path / "d.duckdb")
    assert run_sql(tmp_path / "d.duckdb", "SELECT AVG(amount) FROM sales") == pytest.approx(800, rel=0.01)


def test_same_value_twice_seeds_both(bp):
    bp.metrics = [metric("First"), metric("Second")]
    assert seeded_metrics(bp) == {"First", "Second"}


def test_same_seed_same_data_and_other_seed_differs(bp, tmp_path):
    generate_database(bp, tmp_path / "a.duckdb", seed=7)
    generate_database(bp, tmp_path / "b.duckdb", seed=7)
    generate_database(bp, tmp_path / "c.duckdb", seed=8)
    assert data_hash(tmp_path / "a.duckdb") == data_hash(tmp_path / "b.duckdb")
    assert data_hash(tmp_path / "a.duckdb") != data_hash(tmp_path / "c.duckdb")


def test_foreign_keys_point_at_real_dimension_rows(bp, tmp_path):
    generate_database(bp, tmp_path / "d.duckdb")
    orphans = run_sql(
        tmp_path / "d.duckdb",
        "SELECT COUNT(*) FROM sales s LEFT JOIN regions r USING (region_id) WHERE r.region_id IS NULL",
    )
    assert orphans == 0


def test_build_script_runs_and_rebuilds_identical_data(bp, tmp_path):
    write_pipeline(bp, tmp_path)
    script = tmp_path / "pipeline" / "build.py"
    rebuilt = tmp_path / "rebuilt.duckdb"
    done = subprocess.run([sys.executable, str(script), str(rebuilt)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "pipeline" / "schema.sql").is_file()
    assert data_hash(rebuilt) == data_hash(tmp_path / "pipeline" / "data.duckdb")


def test_build_script_does_not_import_dash2pipe(bp, tmp_path):
    write_pipeline(bp, tmp_path)
    text = (tmp_path / "pipeline" / "build.py").read_text("utf-8")
    assert "import dash2pipe" not in text and "from dash2pipe" not in text
