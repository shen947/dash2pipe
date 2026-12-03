import pytest
from pydantic import ValidationError

from dash2pipe.models import Blueprint, Column, Metric, Observed, Table


def make_metric(**kw):
    base = dict(
        name="Total Sales",
        definition="Sum of order amounts",
        aggregation="sum",
        table="sales",
        column="amount",
        sql="SELECT SUM(amount) FROM sales",
        filters=None,
        observed=Observed(raw="1.2M", value=1_200_000.0),
        confidence="high",
        source="seen",
    )
    base.update(kw)
    return Metric(**base)


def make_bp(**kw):
    base = dict(
        title="Sales overview",
        is_dashboard=True,
        reason=None,
        tables=[
            Table(
                name="sales",
                kind="fact",
                columns=[
                    Column(name="order_id", type="int", role="key"),
                    Column(name="amount", type="float", role="measure"),
                ],
            )
        ],
        joins=[],
        metrics=[make_metric()],
        notes=[],
    )
    base.update(kw)
    return Blueprint(**base)


def test_blueprint_roundtrips_json():
    bp = make_bp()
    again = Blueprint.model_validate_json(bp.model_dump_json())
    assert again == bp


def test_bad_confidence_rejected():
    with pytest.raises(ValidationError):
        make_metric(confidence="sure")


def test_duplicate_metric_names_rejected():
    with pytest.raises(ValidationError):
        make_bp(metrics=[make_metric(), make_metric()])


def test_duplicate_table_or_column_names_rejected():
    col = Column(name="a", type="int", role="key")
    with pytest.raises(ValidationError):
        Table(name="t", kind="fact", columns=[col, col])
    t = Table(name="t", kind="fact", columns=[col])
    with pytest.raises(ValidationError):
        make_bp(tables=[t, t])


def test_not_a_dashboard_needs_only_title_and_flag():
    bp = Blueprint(title="", is_dashboard=False, reason="This is a photo of a cat.")
    assert bp.metrics == [] and bp.tables == []
