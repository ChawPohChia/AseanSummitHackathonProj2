from __future__ import annotations

from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.shortcuts import render
from django.utils import timezone

from tracker.models import IngestionRun, TrackedPost


def _histogram_for_window(start_aware, end_aware) -> tuple[list[int], int]:
    """Counts per score 0–9 for posts with tweet_created_at in [start, end) and a score."""
    qs = TrackedPost.objects.filter(
        tweet_created_at__gte=start_aware,
        tweet_created_at__lt=end_aware,
        sentiment_score__isnull=False,
    ).values_list("sentiment_score", flat=True)

    counts = [0] * 10
    total = 0
    for s in qs:
        if 0 <= s <= 9:
            counts[s] += 1
            total += 1
    return counts, total


def dashboard(request):
    tz_name = getattr(settings, "TIME_ZONE", "Asia/Singapore") or "Asia/Singapore"
    sg = ZoneInfo(tz_name)
    now_utc = timezone.now()
    now_local = now_utc.astimezone(sg)

    end_local = now_local
    hour_start_local = end_local - timedelta(hours=1)
    day_start_local = end_local - timedelta(hours=24)

    hour_start_utc = hour_start_local.astimezone(ZoneInfo("UTC"))
    day_start_utc = day_start_local.astimezone(ZoneInfo("UTC"))
    end_utc = end_local.astimezone(ZoneInfo("UTC"))

    hour_counts, hour_total = _histogram_for_window(hour_start_utc, end_utc)
    day_counts, day_total = _histogram_for_window(day_start_utc, end_utc)

    last_ok = (
        IngestionRun.objects.filter(success=True)
        .order_by("-finished_at")
        .first()
    )
    recent_runs = IngestionRun.objects.order_by("-started_at")[:12]

    context = {
        "tz_name": tz_name,
        "now_local_display": now_local.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "hour_label": "Last 1 hour (post time on X, Singapore wall clock)",
        "day_label": "Last 24 hours (post time on X, Singapore wall clock)",
        "hour_counts": hour_counts,
        "day_counts": day_counts,
        "hour_total": hour_total,
        "day_total": day_total,
        "last_ingest_ok_at": (
            last_ok.finished_at.astimezone(sg).strftime("%Y-%m-%d %H:%M:%S %Z")
            if last_ok and last_ok.finished_at
            else None
        ),
        "recent_runs": recent_runs,
    }
    return render(request, "tracker/dashboard.html", context)
