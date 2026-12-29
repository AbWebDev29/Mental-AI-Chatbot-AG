"""Shared Gemini client for chat and emotion analysis."""
import os
from typing import List, Optional, Tuple, Union

from google import genai
from google.genai import types

MODEL_NAME = "gemini-3.5-flash-lite"
_client: Optional[genai.Client] = None


def has_api_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def generate(system: str, user: Union[str, List[Tuple[str, str]]], temperature: float,
             max_output_tokens: int, json_output: bool = False, timeout_s: int = 30,
             thinking_level: Optional[str] = None) -> str:
    """user is one message, or a conversation as (role, text) pairs with roles "user" and "model".

    Return the model's text. Raises on API errors and on empty or blocked replies."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    contents = user if isinstance(user, str) else [
        types.Content(role=role, parts=[types.Part(text=text)]) for role, text in user
    ]
    response = _client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json" if json_output else None,
            thinking_config=types.ThinkingConfig(thinking_level=thinking_level) if thinking_level else None,
            http_options=types.HttpOptions(
                timeout=timeout_s * 1000,
                retry_options=types.HttpRetryOptions(
                    attempts=2, initial_delay=1, http_status_codes=[429, 500, 502, 503, 504]),
            ),
        ),
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini returned no text (blocked or out of output tokens)")
    return text
