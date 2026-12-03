"""The round-trip check: run each metric's SQL on the synthetic data and compare it with the screenshot."""

from __future__ import annotations

from pathlib import Path

import duckdb

from .models import Blueprint, MetricCheck
from .pipeline import SANDBOX, seeded_metrics, validate_metric_sql

__all__ = ["MetricCheck", "check_roundtrip"]


def _unseeded_reason(metric) -> str:
    if metric.filters and metric.filters.strip():
        return "filtered metric: v1 does not seed data for filters"
    if metric.aggregation not in ("sum", "count", "avg"):
        return f"v1 can only reproduce sum, count and avg metrics (this one is {metric.aggregation})"
    return "v1 could not seed this metric (key or foreign-key column, conflicting metric, or too many rows)"


def check_roundtrip(bp: Blueprint, db_path: Path, tolerance: float = 0.01) -> list[MetricCheck]:
    """Compare every metric with the number visible in the screenshot.

    match      the SQL, run on the synthetic data, reproduces the on-screen number
    mismatch   it runs but gives a different number (the SQL or the model is probably wrong)
    unchecked  there is nothing fair to compare (no visible number, or not seedable in v1)
    sql_invalid the SQL does not bind to the model or fails when run
    """
    errors = validate_metric_sql(bp)
    seeded = seeded_metrics(bp)
    con = duckdb.connect(str(db_path), read_only=True, config=SANDBOX)
    results: list[MetricCheck] = []
    try:
        for metric in bp.metrics:
            expected = metric.observed.value if metric.observed else None
            if errors.get(metric.name):
                results.append(MetricCheck(name=metric.name, status="sql_invalid", expected=expected,
                                           detail=errors[metric.name] or ""))
                continue
            if expected is None:
                results.append(MetricCheck(name=metric.name, status="unchecked",
                                           detail="no number visible on screen to compare against"))
                continue
            if metric.name not in seeded:
                results.append(MetricCheck(name=metric.name, status="unchecked", expected=expected,
                                           detail=_unseeded_reason(metric)))
                continue
            try:
                row = con.execute(metric.sql.strip().rstrip(";")).fetchone()
            except duckdb.Error as exc:
                results.append(MetricCheck(name=metric.name, status="sql_invalid", expected=expected,
                                           detail=str(exc).splitlines()[0][:200]))
                continue
            try:
                actual = float(row[0]) if row and row[0] is not None else None
            except (TypeError, ValueError):
                actual = None
            if actual is None:
                results.append(MetricCheck(name=metric.name, status="mismatch", expected=expected,
                                           detail="the query did not return a number"))
                continue
            error = abs(actual - expected) / abs(expected) if expected else abs(actual)
            status = "match" if error <= tolerance else "mismatch"
            results.append(MetricCheck(name=metric.name, status=status, expected=expected, actual=actual,
                                       detail=f"off by {error * 100:.1f}%"))
    finally:
        con.close()
    return results
