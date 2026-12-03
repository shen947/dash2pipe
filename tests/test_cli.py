import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import dash2pipe.cli as cli
from test_extract import GOOD, FakeClient

runner = CliRunner()


@pytest.fixture
def shot(tmp_path) -> Path:
    p = tmp_path / "shot.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n")
    return p


def use_client(monkeypatch, *replies: str) -> FakeClient:
    client = FakeClient(*replies)
    monkeypatch.setattr(cli, "make_client", lambda api_key: client)
    return client


def test_demo_works_without_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = tmp_path / "demo"
    result = runner.invoke(cli.app, ["demo", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert (out / "evidence.md").is_file() and (out / "pipeline" / "data.duckdb").is_file()
    assert (out / "screenshot.png").is_file()
    assert "3 match" in result.output  # sum, count and avg all reproduced


@pytest.mark.parametrize(
    "sample,expected",
    [
        ("retail", "3 match, 0 mismatch, 2 unchecked"),
        ("saas", "2 match, 1 mismatch, 2 unchecked"),  # the deliberately wrong query is caught
        ("logistics", "3 match, 0 mismatch, 2 unchecked"),
    ],
)
def test_every_bundled_sample_gives_the_documented_result(sample, expected, tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = runner.invoke(cli.app, ["demo", "--sample", sample, "--out", str(tmp_path / sample)])
    assert result.exit_code == 0, result.output
    assert expected in result.output


def test_unknown_sample_is_a_clean_error(tmp_path):
    result = runner.invoke(cli.app, ["demo", "--sample", "nope", "--out", str(tmp_path / "x")])
    assert result.exit_code == 2 and "retail" in result.output


def test_run_without_key_exits_2_with_message(tmp_path, shot, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = runner.invoke(cli.app, ["run", str(shot), "--out", str(tmp_path / "o")])
    assert result.exit_code == 2
    assert "ANTHROPIC_API_KEY" in result.output and "demo" in result.output


def test_run_with_missing_file_exits_2(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    result = runner.invoke(cli.app, ["run", str(tmp_path / "nope.png"), "--out", str(tmp_path / "o")])
    assert result.exit_code == 2 and "not found" in result.output


def test_run_not_a_dashboard_prints_reason_and_writes_nothing(tmp_path, shot, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    use_client(monkeypatch, json.dumps({"title": "", "is_dashboard": False, "reason": "A photo of a cat."}))
    out = tmp_path / "o"
    result = runner.invoke(cli.app, ["run", str(shot), "--out", str(out)])
    assert result.exit_code == 1 and "A photo of a cat." in result.output
    assert not out.exists()


def test_run_extraction_failure_is_a_clean_message(tmp_path, shot, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    use_client(monkeypatch, "not json at all")
    result = runner.invoke(cli.app, ["run", str(shot), "--out", str(tmp_path / "o")])
    assert result.exit_code == 1 and "usable blueprint" in result.output
    assert "Traceback" not in result.output


def test_run_end_to_end_with_fake_model(tmp_path, shot, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    use_client(monkeypatch, json.dumps(GOOD))
    out = tmp_path / "o"
    result = runner.invoke(cli.app, ["run", str(shot), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert (out / "checks.json").is_file() and (out / "metrics" / "total_sales.sql").is_file()
    assert "inference" in result.output.lower()


def test_key_never_appears_in_outputs(tmp_path, shot, monkeypatch):
    secret = "sk-ant-SECRETKEY-9f8e7d"
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    use_client(monkeypatch, json.dumps(GOOD))
    out = tmp_path / "o"
    result = runner.invoke(cli.app, ["run", str(shot), "--out", str(out)])
    assert result.exit_code == 0
    assert secret not in result.output
    for path in out.rglob("*"):
        if path.is_file():
            assert secret.encode() not in path.read_bytes(), path


def test_build_rebuilds_from_an_edited_blueprint_without_a_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    first = tmp_path / "first"
    assert runner.invoke(cli.app, ["demo", "--sample", "saas", "--out", str(first)]).exit_code == 0
    edited = json.loads((first / "blueprint.json").read_text())
    for m in edited["metrics"]:  # the user fixes the planted wrong query by hand
        if m["name"] == "Active Customers":
            m["sql"] = 'SELECT COUNT(*) FROM subscriptions'
    path = tmp_path / "fixed.json"
    path.write_text(json.dumps(edited))
    out = tmp_path / "second"
    result = runner.invoke(cli.app, ["build", str(path), "--out", str(out), "--screenshot", str(first / "screenshot.png")])
    assert result.exit_code == 0, result.output
    assert "3 match, 0 mismatch" in result.output
    assert (out / "screenshot.png").is_file()


def test_build_rejects_missing_and_invalid_blueprints(tmp_path):
    missing = runner.invoke(cli.app, ["build", str(tmp_path / "nope.json"), "--out", str(tmp_path / "o")])
    assert missing.exit_code == 2 and "not found" in missing.output
    bad = tmp_path / "bad.json"
    bad.write_text('{"title": 1}')
    result = runner.invoke(cli.app, ["build", str(bad), "--out", str(tmp_path / "o")])
    assert result.exit_code == 2 and "blueprint" in result.output.lower()
    assert not (tmp_path / "o").exists()


def test_schema_prints_valid_json_schema():
    result = runner.invoke(cli.app, ["schema"])
    assert result.exit_code == 0
    schema = json.loads(result.output)
    assert "metrics" in schema["properties"] and "tables" in schema["properties"]


def test_site_command_passes_the_repo_url(tmp_path, monkeypatch):
    out = tmp_path / "s"
    assert runner.invoke(cli.app, ["demo", "--out", str(out)]).exit_code == 0
    docs = tmp_path / "docs"
    result = runner.invoke(cli.app, ["site", str(out), "--dest", str(docs), "--repo-url", "https://github.com/a/b"])
    assert result.exit_code == 0, result.output
    assert "https://github.com/a/b" in (docs / "index.html").read_text()


def test_run_model_flag_overrides_environment(tmp_path, shot, monkeypatch):
    seen = {}
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(cli, "make_client", lambda api_key, model=None: seen.setdefault("model", model) and FakeClient(GOOD))
    runner.invoke(cli.app, ["run", str(shot), "--out", str(tmp_path / "o"), "--model", "my-model"])
    assert seen["model"] == "my-model"
