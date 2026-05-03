"""Score weather-related post sentiment 0–9 using OpenAI chat completions."""

from __future__ import annotations

import json
import re
from typing import Any

from django.conf import settings
from openai import OpenAI

SYSTEM_PROMPT = """You classify the emotional sentiment of a social post about weather,
especially in relation to Singapore when relevant.

Return ONLY a JSON object with one integer field "score" between 0 and 9 inclusive:
- 0 = very unhappy / very negative about the weather situation
- 4 = neutral / no strong feeling
- 9 = extremely happy / very positive about the weather situation

Use the full range when justified. If the post is not really about weather mood,
still infer a best-effort sentiment toward the weather content mentioned."""

USER_TEMPLATE = """Post text:
---
{text}
---
Reply with JSON: {{"score": <int 0-9>}}"""


def score_post(text: str) -> tuple[int, dict[str, Any]]:
    """
    Returns (score 0-9, raw_response_meta dict with model id for storage).
    """
    key = settings.OPENAI_API_KEY
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    client = OpenAI(api_key=key)
    model = settings.OPENAI_MODEL

    resp = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(text=text[:8000])},
        ],
        temperature=0.2,
    )
    content = (resp.choices[0].message.content or "").strip()
    score = _parse_score(content)
    meta = {
        "model": resp.model,
        "raw_content": content[:2000],
    }
    return score, meta


def _parse_score(content: str) -> int:
    try:
        data = json.loads(content)
        s = int(data["score"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        m = re.search(r'"score"\s*:\s*(\d+)', content)
        if not m:
            raise ValueError("Could not parse sentiment score from model output.")
        s = int(m.group(1))
    if s < 0:
        s = 0
    if s > 9:
        s = 9
    return s
