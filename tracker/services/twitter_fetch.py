"""Read-only X (Twitter) recent search via API v2."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import tweepy
from django.conf import settings
from django.utils import timezone as dj_tz


@dataclass
class TweetRecord:
    tweet_id: str
    text: str
    author_username: str
    author_id: str
    tweet_created_at: datetime
    raw: dict[str, Any]


def fetch_recent_weather_posts(max_results: int) -> list[TweetRecord]:
    """
    Fetch up to max_results posts (paginates with next_token when N > 100).
    Read-only: search only.
    """
    token = settings.TWITTER_BEARER_TOKEN
    if not token:
        raise RuntimeError("TWITTER_BEARER_TOKEN is not set.")

    client = tweepy.Client(bearer_token=token)
    query = settings.TWITTER_SEARCH_QUERY
    remaining = min(max(1, max_results), 500)
    out: list[TweetRecord] = []
    next_token: str | None = None

    while remaining > 0:
        batch = min(remaining, 100)
        kwargs: dict[str, Any] = {
            "query": query,
            "max_results": batch,
            "tweet_fields": ["created_at", "author_id", "text"],
            "expansions": ["author_id"],
            "user_fields": ["username"],
        }
        if next_token:
            kwargs["next_token"] = next_token

        resp = client.search_recent_tweets(**kwargs)
        if resp.errors:
            parts = [str(e) for e in resp.errors]
            raise RuntimeError("X API errors: " + "; ".join(parts))

        users_by_id: dict[str, Any] = {}
        if resp.includes and "users" in resp.includes:
            for u in resp.includes["users"]:
                users_by_id[str(u.id)] = u

        if not resp.data:
            break

        for t in resp.data:
            uid = str(t.author_id) if t.author_id else ""
            username = ""
            if uid and uid in users_by_id:
                username = getattr(users_by_id[uid], "username", "") or ""

            created = t.created_at
            if created is None:
                continue
            if dj_tz.is_naive(created):
                created = dj_tz.make_aware(created, dj_tz.utc)

            raw = {
                "id": str(t.id),
                "text": t.text or "",
                "author_id": uid,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            out.append(
                TweetRecord(
                    tweet_id=str(t.id),
                    text=t.text or "",
                    author_username=username,
                    author_id=uid,
                    tweet_created_at=created,
                    raw=raw,
                )
            )

        remaining -= len(resp.data)
        meta = resp.meta or {}
        next_token = meta.get("next_token")
        if not next_token:
            break

    return out
