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
