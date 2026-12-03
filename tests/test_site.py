import json
from importlib import resources
from pathlib import Path

import pytest

from dash2pipe.site import build_site
from dash2pipe.workflow import build_all
from conftest import metric

SAMPLE_PNG = Path(str(resources.files("dash2pipe") / "samples" / "sample_dashboard.png"))


@pytest.fixture
def samples(bp, tmp_path):
    a, b = tmp_path / "results" / "retail demo", tmp_path / "results" / "retail-demo"
    build_all(bp, a, screenshot=SAMPLE_PNG)
    (a / "source.json").write_text(json.dumps({"credit": "Invented sample", "url": "https://example.com/x"}))
    bp.title = "Second sample"
    build_all(bp, b, screenshot=SAMPLE_PNG)
    return [a, b]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_index_lists_every_sample_with_distinct_pages(samples, tmp_path):
    dest = tmp_path / "docs"
    build_site(samples, dest)
    index = read(dest / "index.html")
    assert "Sales overview" in index and "Second sample" in index
    pages = sorted(p.parent.name for p in dest.glob("*/index.html"))
    assert len(pages) == 2 and len(set(pages)) == 2  # colliding folder names stay distinct


def test_sample_page_contains_metrics_checks_sql_and_model(samples, tmp_path):
    dest = tmp_path / "docs"
    build_site(samples, dest)
    first = sorted(dest.glob("*/index.html"))[0]
    page = read(first)
    assert "Total Sales" in page and "Order Count" in page
    assert "match" in page and "SELECT SUM(amount) FROM sales" in page
    assert "erDiagram" in page
    assert (first.parent / "screenshot.png").is_file()
    assert (first.parent / "pipeline" / "build.py").is_file()


def test_pages_state_the_inference_disclaimer(samples, tmp_path):
    dest = tmp_path / "docs"
    build_site(samples, dest)
    for page in [dest / "index.html", *dest.glob("*/index.html")]:
        assert "not the real schema" in read(page).lower(), page


def test_no_api_key_or_calls_home(samples, tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-LEAK-ME")
    dest = tmp_path / "docs"
    build_site(samples, dest)
    for page in [dest / "index.html", *dest.glob("*/index.html")]:
        text = read(page)
        assert "fetch(" not in text and "api.anthropic.com" not in text
        assert "sk-ant-LEAK-ME" not in text and "XMLHttpRequest" not in text


def test_hostile_text_is_escaped(bp, tmp_path):
    bp.title = "<img src=x onerror=alert(1)>"
    bp.metrics = [metric("<script>alert(1)</script>")]
    folder = tmp_path / "r" / "evil"
    build_all(bp, folder, screenshot=SAMPLE_PNG)
    (folder / "source.json").write_text(json.dumps({"credit": "<b>x</b>", "url": "javascript:alert(1)"}))
    dest = tmp_path / "docs"
    build_site([folder], dest)
    for page in [dest / "index.html", *dest.glob("*/index.html")]:
        text = read(page)
        assert "<script>alert(1)" not in text and "<img src=x" not in text and "<b>x</b>" not in text
        assert 'href="javascript:' not in text


def test_credit_line_is_shown(samples, tmp_path):
    dest = tmp_path / "docs"
    build_site(samples, dest)
    assert "Invented sample" in "".join(read(p) for p in dest.glob("*/index.html"))


def test_folder_without_blueprint_gives_a_clear_error(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(FileNotFoundError, match="blueprint.json"):
        build_site([tmp_path / "empty"], tmp_path / "docs")
