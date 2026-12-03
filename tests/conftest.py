"""Shared fixtures: a small hand-built Blueprint used across test modules."""

import pytest

from dash2pipe.models import Blueprint, Column, Join, Metric, Observed, Table


def metric(name, aggregation="sum", column="amount", sql=None, observed="1.2M", value=1_200_000.0,
           filters=None, source="seen", table="sales"):
    return Metric(
        name=name,
        definition=f"{name} (test)",
        aggregation=aggregation,
        table=table,
        column=column,
        sql=sql if sql is not None else f"SELECT SUM({column}) FROM {table}",
        filters=filters,
        observed=Observed(raw=observed, value=value) if observed is not None else None,
        confidence="high",
        source=source,
    )


@pytest.fixture
def bp() -> Blueprint:
    return Blueprint(
        title="Sales overview",
        is_dashboard=True,
        tables=[
            Table(
                name="sales",
                kind="fact",
                columns=[
                    Column(name="order_id", type="int", role="key"),
                    Column(name="region_id", type="int", role="key"),
                    Column(name="amount", type="float", role="measure"),
                    Column(name="order_date", type="date", role="dimension"),
                ],
            ),
            Table(
                name="regions",
                kind="dim",
                columns=[
                    Column(name="region_id", type="int", role="key"),
                    Column(name="name", type="text", role="dimension"),
                ],
            ),
        ],
        joins=[Join(left="sales.region_id", right="regions.region_id")],
        metrics=[
            metric("Total Sales"),
            metric("Order Count", "count", None, "SELECT COUNT(*) FROM sales", "1,500", 1500.0,
                   source="guessed"),
        ],
        notes=["Test fixture."],
    )
