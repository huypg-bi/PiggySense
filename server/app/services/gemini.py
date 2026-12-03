"""The only door to the LLM.

Guardrail: Gemini is used to read unstructured text/images, suggest categories and write
narrative feedback. It never computes sums, averages or balances.
"""

import logging
from typing import Any, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)
Result = TypeVar("Result", bound=BaseModel)
TIMEOUT_MS = 30_000


def generate_structured(
    instruction: str, contents: list[Any], schema: type[Result], temperature: float = 0.1
) -> Result:
    """Return the model's JSON answer validated against `schema`."""
    settings = get_settings()
    key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    if not key:
        raise ServiceUnavailableError("Chưa cấu hình GEMINI_API_KEY trong server/.env")

    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    config = types.GenerateContentConfig(
        system_instruction=instruction,
        response_mime_type="application/json",
        response_schema=schema,
        temperature=temperature,
    )
    for model in settings.gemini_model_list:
        try:
            response = client.models.generate_content(model=model, contents=contents, config=config)
            return schema.model_validate_json(response.text or "")
        except Exception as error:  # overloaded, retired, timeout or malformed: try the next
            logger.warning(
                "Gemini model %s failed: %s %s",
                model,
                type(error).__name__,
                getattr(error, "code", ""),
            )
    raise ServiceUnavailableError("Dịch vụ AI đang bận hoặc không phản hồi, bạn thử lại sau nhé")
