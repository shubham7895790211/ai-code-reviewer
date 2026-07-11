"""
LLM service layer.

Wraps calls to the Anthropic API, sends the code-review prompt, and parses
the model's JSON response into our Pydantic ReviewResponse model.

Swap `_call_anthropic` for another provider (OpenAI, etc.) if desired -
the rest of the app only depends on `review_code()`.
"""
import json
import os
import re
from typing import List, Optional

from anthropic import Anthropic
from dotenv import load_dotenv

from .models import ReviewResponse
from .prompts import SYSTEM_PROMPT, build_user_prompt

load_dotenv()

MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
_client: Optional[Anthropic] = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        _client = Anthropic(api_key=api_key)
    return _client


def _extract_json(text: str) -> dict:
    """The model is instructed to return pure JSON, but this strips any
    accidental markdown fences or leading/trailing text defensively."""
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1:
            text = text[first_brace : last_brace + 1]
    return json.loads(text)


def review_code(code: str, language: str, focus_areas: Optional[List[str]] = None) -> ReviewResponse:
    """Send code to the LLM and return a structured ReviewResponse."""
    client = _get_client()
    user_prompt = build_user_prompt(code, language, focus_areas)

    message = client.messages.create(
        model=MODEL_NAME,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw_text = "".join(block.text for block in message.content if block.type == "text")
    data = _extract_json(raw_text)
    data["language"] = language
    return ReviewResponse(**data)
