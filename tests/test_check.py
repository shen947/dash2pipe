import pytest

from dash2pipe.check import check_roundtrip
from dash2pipe.pipeline import generate_database
from dash2pipe.render import render_outputs
from conftest import metric


@pytest.fixture
def db(bp, tmp_path):
    path = tmp_path / "d.duckdb"
    return path


def run(bp, db):
    generate_database(bp, db)
    return {c.name: c for c in check_roundtrip(bp, db)}


def test_match_within_tolerance(bp, db):
    checks = run(bp, db)
    assert checks["Total Sales"].status == "match"
    assert checks["Total Sales"].expected == 1_200_000.0
    assert checks["Total Sales"].actual == pytest.approx(1_200_000, rel=0.01)
    assert checks["Order Count"].status == "match"


def test_mismatch_outside_tolerance(bp, db):
    bp.metrics = [metric("Inflated", sql="SELECT SUM(amount) * 1.05 FROM sales")]
    check = run(bp, db)["Inflated"]
    assert check.status == "mismatch" and "5" in check.detail


def test_metric_without_observed_value_is_unchecked_not_mismatch(bp, db):
    bp.metrics = [metric("Hidden", observed=None)]
    check = run(bp, db)["Hidden"]
    assert check.status == "unchecked" and "number" in check.detail


def test_filtered_metric_is_unchecked(bp, db):
    bp.metrics = [metric("UAE only", filters="region = 'UAE'")]
    check = run(bp, db)["UAE only"]
    assert check.status == "unchecked" and "filter" in check.detail.lower()


def test_unseedable_aggregation_is_unchecked_with_reason(bp, db):
    bp.metrics = [metric("Margin", "ratio", None, "SELECT 0.12", "12%", 12.0)]
    check = run(bp, db)["Margin"]
    assert check.status == "unchecked" and "v1" in check.detail


def test_invalid_sql_status(bp, db):
    bp.metrics = [metric("Broken", sql="SELECT SUM(nope) FROM sales")]
    assert run(bp, db)["Broken"].status == "sql_invalid"


def test_runtime_error_is_reported_not_raised(bp, db):
    bp.metrics = [metric("Cast", sql="SELECT SUM(CAST('abc' AS INTEGER)) FROM sales")]
    assert run(bp, db)["Cast"].status == "sql_invalid"


def test_null_result_is_a_mismatch_not_a_crash(bp, db):
    bp.metrics = [metric("Empty", sql="SELECT SUM(amount) FROM sales WHERE 1 = 0")]
    check = run(bp, db)["Empty"]
    assert check.status == "mismatch" and check.actual is None


def test_one_bad_metric_does_not_stop_the_others(bp, db):
    bp.metrics = [metric("Broken", sql="SELECT nope"), metric("Fine")]
    checks = run(bp, db)
    assert checks["Broken"].status == "sql_invalid" and checks["Fine"].status == "match"


def test_check_cannot_modify_the_database(bp, db):
    bp.metrics = [metric("Evil", sql="DELETE FROM sales")]
    generate_database(bp, db)
    assert check_roundtrip(bp, db)[0].status == "sql_invalid"


def test_evidence_contains_check_table(bp, db, tmp_path):
    generate_database(bp, db)
    checks = check_roundtrip(bp, db)
    out = tmp_path / "out"
    render_outputs(bp, out, checks)
    text = (out / "evidence.md").read_text("utf-8")
    assert "## Round-trip check" in text and "| Total Sales | match |" in text
    assert (out / "checks.json").is_file()
