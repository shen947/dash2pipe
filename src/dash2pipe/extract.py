"""Screenshot -> Blueprint, using a vision model through an injectable client."""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Protocol

from pydantic import ValidationError

from .models import Blueprint
from .numbers import parse_number
from .prompts import SYSTEM_PROMPT, USER_PROMPT

MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # the API's per-image limit
NOT_A_DASHBOARD = "The image does not look like a dashboard, chart or report."


class ExtractionError(Exception):
    """Raised when a Blueprint could not be obtained from the screenshot."""


class LLMClient(Protocol):
    def complete_json(self, system: str, image_path: Path) -> str:
        """Send the screenshot with ``system`` instructions; return the model's raw text."""


class AnthropicClient:
    """LLMClient backed by the Anthropic API, using the caller's own key."""

    def __init__(self, api_key: str, model: str, max_tokens: int = 4096, http_client=None) -> None:
        import anthropic

        self._anthropic = anthropic
        # http_client is only for tests (a fake transport); normal use leaves it out.
        self._client = anthropic.Anthropic(api_key=api_key, http_client=http_client, max_retries=1)
        self._model = model
        self._max_tokens = max_tokens

    def complete_json(self, system: str, image_path: Path) -> str:
        media_type = MEDIA_TYPES[image_path.suffix.lower()]
        data = base64.standard_b64encode(image_path.read_bytes()).decode("ascii")
        try:
            msg = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {"type": "base64", "media_type": media_type, "data": data},
                            },
                            {"type": "text", "text": USER_PROMPT},
                        ],
                    }
                ],
            )
        except self._anthropic.APIError as exc:  # never include the key in the message
            raise ExtractionError(f"Anthropic API error ({type(exc).__name__}): {exc}") from None
        return "".join(block.text for block in msg.content if block.type == "text")


def _json_text(reply: str) -> str:
    start, end = reply.find("{"), reply.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the reply")
    return reply[start : end + 1]


def extract_blueprint(image_path: Path, client: LLMClient) -> Blueprint:
    """Read a dashboard screenshot and return the inferred Blueprint.

    The model is asked once, and once more if its reply is not valid JSON for the schema.
    """
    image_path = Path(image_path)
    if not image_path.is_file():
        raise ExtractionError(f"Screenshot not found: {image_path}")
    if image_path.suffix.lower() not in MEDIA_TYPES:
        raise ExtractionError(
            f"Unsupported image type {image_path.suffix!r}; use PNG, JPEG, WebP or GIF."
        )
    if image_path.stat().st_size > MAX_IMAGE_BYTES:
        raise ExtractionError("Screenshot is larger than 5 MB; please resize it.")

    system = SYSTEM_PROMPT
    last_error = "unknown error"
    bp: Blueprint | None = None
    for _ in range(2):
        reply = client.complete_json(system, image_path)
        try:
            bp = Blueprint.model_validate(json.loads(_json_text(reply)))
            break
        except (ValueError, ValidationError) as exc:  # JSONDecodeError is a ValueError
            last_error = str(exc).splitlines()[0][:200]
            system = (
                SYSTEM_PROMPT
                + f"\n\nYour previous reply was invalid ({last_error}). "
                "Reply with ONLY a valid JSON object in the shape above."
            )
    if bp is None:
        raise ExtractionError(f"The model did not return a usable blueprint ({last_error}).")

    if not bp.is_dashboard:
        return Blueprint(
            title=bp.title, is_dashboard=False, reason=bp.reason or NOT_A_DASHBOARD
        )
    for metric in bp.metrics:
        if metric.observed and metric.observed.value is None:
            metric.observed.value = parse_number(metric.observed.raw)
    return bp
