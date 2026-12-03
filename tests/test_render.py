import json

import pytest

from dash2pipe.models import Blueprint
from dash2pipe.render import render_outputs, slugify, to_mermaid, unique_slugs
from conftest import metric


@pytest.mark.parametrize(
    "name,expected",
    [
        ("Total Sales (AED)", "total_sales_aed"),
        ('a/b "c"', "a_b_c"),
        ("../../etc/passwd", "etc_passwd"),
        ("Café Revenue", "cafe_revenue"),
    ],
)
def test_slugify(name, expected):
    assert slugify(name) == expected


def test_slugify_arabic_only_name_falls_back_and_is_stable():
    a, b = slugify("إجمالي المبيعات"), slugify("عدد الطلبات")
    assert a.startswith("metric_") and b.startswith("metric_")
    assert a != b and a == slugify("إجمالي المبيعات")


def test_distinct_slugs_for_colliding_names():
    slugs = unique_slugs(["Total Sales", "total-sales", "TOTAL SALES"])
    assert len(set(slugs)) == 3


def test_mermaid_has_every_table_and_join(bp):
    text = to_mermaid(bp)
    assert text.startswith("erDiagram")
    assert "sales" in text and "regions" in text
    assert "sales }o--|| regions" in text


def test_mermaid_survives_odd_names(bp):
    bp.tables[0].name = "order items"
    bp.joins = []
    bp.metrics = []
    assert "order_items" in to_mermaid(bp)


def test_evidence_splits_seen_and_guessed(bp, tmp_path):
    render_outputs(bp, tmp_path)
    text = (tmp_path / "evidence.md").read_text(encoding="utf-8")
    assert text.startswith("Inference, not the real schema.")
    seen, guessed = text.split("## Guessed")
    assert "Total Sales" in seen and "Order Count" not in seen
    assert "Order Count" in guessed


def test_outputs_written(bp, tmp_path):
    render_outputs(bp, tmp_path)
    for rel in ["blueprint.md", "model.mmd", "evidence.md", "blueprint.json",
                "metrics/total_sales.sql", "metrics/order_count.sql"]:
        assert (tmp_path / rel).is_file(), rel
    assert Blueprint.model_validate(json.loads((tmp_path / "blueprint.json").read_text("utf-8")))
    assert "SELECT SUM(amount) FROM sales" in (tmp_path / "metrics/total_sales.sql").read_text("utf-8")


def test_hostile_metric_name_cannot_escape_output_dir(bp, tmp_path):
    bp.metrics = [metric("../../evil")]
    out = tmp_path / "out"
    render_outputs(bp, out)
    assert not (tmp_path / "evil.sql").exists()
    assert all(p.resolve().is_relative_to(out.resolve()) for p in out.rglob("*"))
