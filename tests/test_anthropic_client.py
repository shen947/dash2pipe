"""The one live-call path, tested against the real SDK with a fake HTTP transport (no network)."""

import base64
import json

import pytest

try:  # newer anthropic SDKs depend on httpx2, older ones on httpx
    import httpx2 as httpx
except ImportError:
    import httpx

from dash2pipe.extract import AnthropicClient, ExtractionError, extract_blueprint
from test_extract import GOOD

KEY = "sk-ant-TEST-KEY-123"


def message(text: str) -> dict:
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "m", "stop_reason": "end_turn",
            "stop_sequence": None, "content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": 1, "output_tokens": 1}}


@pytest.fixture
def png(tmp_path):
    p = tmp_path / "shot.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n" + b"fake-image-bytes")
    return p


def client_with(handler) -> AnthropicClient:
    return AnthropicClient(KEY, "claude-test-model", http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_request_has_model_system_prompt_and_the_image(png):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        # the SDK sends the key as x-api-key (older versions) or "Authorization: Bearer" (newer)
        seen["key"] = request.headers.get("x-api-key") or request.headers.get("authorization", "").removeprefix("Bearer ")
        seen["host"] = request.url.host
        seen["path"] = request.url.path
        return httpx.Response(200, json=message(json.dumps(GOOD)))

    bp = extract_blueprint(png, client_with(handler))
    body = seen["body"]
    assert seen["path"].endswith("/v1/messages") and seen["key"] == KEY
    assert seen["host"] == "api.anthropic.com"  # the key only ever goes to Anthropic
    assert body["model"] == "claude-test-model" and "INFERENCE" in body["system"]
    image, text = body["messages"][0]["content"]
    assert image["type"] == "image" and image["source"]["media_type"] == "image/png"
    assert base64.b64decode(image["source"]["data"]).endswith(b"fake-image-bytes")
    assert text["type"] == "text"
    assert bp.title == "Sales overview"


def test_jpeg_gets_the_right_media_type(tmp_path):
    seen = {}
    jpg = tmp_path / "x.JPG"
    jpg.write_bytes(b"\xff\xd8\xff")

    def handler(request):
        seen["media"] = json.loads(request.content)["messages"][0]["content"][0]["source"]["media_type"]
        return httpx.Response(200, json=message(json.dumps(GOOD)))

    extract_blueprint(jpg, client_with(handler))
    assert seen["media"] == "image/jpeg"


def test_api_error_becomes_a_clean_message_without_the_key(png):
    def handler(request):
        return httpx.Response(401, json={"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}})

    with pytest.raises(ExtractionError) as excinfo:
        extract_blueprint(png, client_with(handler))
    text = str(excinfo.value)
    assert "AuthenticationError" in text and KEY not in text


def test_bad_json_from_the_api_is_retried_once(png):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, json=message("not json" if len(calls) == 1 else json.dumps(GOOD)))

    assert extract_blueprint(png, client_with(handler)).title == "Sales overview"
    assert len(calls) == 2
