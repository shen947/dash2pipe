import json
from pathlib import Path

import pytest

from dash2pipe.extract import ExtractionError, extract_blueprint

GOOD = {
    "title": "Sales overview",
    "is_dashboard": True,
    "reason": None,
    "tables": [
        {
            "name": "sales",
            "kind": "fact",
            "columns": [
                {"name": "order_id", "type": "int", "role": "key"},
                {"name": "amount", "type": "float", "role": "measure"},
            ],
        }
    ],
    "joins": [],
    "metrics": [
        {
            "name": "Total Sales",
            "definition": "Sum of order amounts",
            "aggregation": "sum",
            "table": "sales",
            "column": "amount",
            "sql": "SELECT SUM(amount) FROM sales",
            "filters": None,
            "observed": {"raw": "AED 3,400"},
            "confidence": "high",
            "source": "seen",
        }
    ],
    "notes": [],
}


class FakeClient:
    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.calls: list[str] = []

    def complete_json(self, system: str, image_path: Path) -> str:
        self.calls.append(system)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


def image(tmp_path) -> Path:
    p = tmp_path / "shot.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n")
    return p


def test_valid_json_becomes_blueprint(tmp_path):
    bp = extract_blueprint(image(tmp_path), FakeClient(json.dumps(GOOD)))
    assert bp.title == "Sales overview"
    assert bp.metrics[0].name == "Total Sales"


def test_json_inside_code_fence_is_accepted(tmp_path):
    reply = "Here you go:\n```json\n" + json.dumps(GOOD) + "\n```"
    assert extract_blueprint(image(tmp_path), FakeClient(reply)).is_dashboard


def test_observed_value_is_parsed(tmp_path):
    bp = extract_blueprint(image(tmp_path), FakeClient(json.dumps(GOOD)))
    assert bp.metrics[0].observed.value == 3400.0


def test_not_a_dashboard(tmp_path):
    reply = json.dumps(
        {"title": "", "is_dashboard": False, "reason": "This is a photo of a cat."}
    )
    bp = extract_blueprint(image(tmp_path), FakeClient(reply))
    assert bp.is_dashboard is False and bp.metrics == [] and bp.tables == []
    assert bp.reason


def test_not_a_dashboard_drops_invented_content_and_fills_reason(tmp_path):
    invented = dict(GOOD, is_dashboard=False, reason=None)
    bp = extract_blueprint(image(tmp_path), FakeClient(json.dumps(invented)))
    assert bp.metrics == [] and bp.tables == [] and bp.reason


def test_invalid_json_retries_once_then_raises(tmp_path):
    client = FakeClient("this is not json")
    with pytest.raises(ExtractionError):
        extract_blueprint(image(tmp_path), client)
    assert len(client.calls) == 2
    assert "invalid" in client.calls[1].lower()  # retry tells the model what went wrong


def test_missing_field_retries_once(tmp_path):
    broken = {k: v for k, v in GOOD.items() if k != "title"}
    client = FakeClient(json.dumps(broken), json.dumps(GOOD))
    bp = extract_blueprint(image(tmp_path), client)
    assert bp.title == "Sales overview" and len(client.calls) == 2


def test_missing_image_raises_clear_error(tmp_path):
    with pytest.raises(ExtractionError, match="not found"):
        extract_blueprint(tmp_path / "nope.png", FakeClient("{}"))
