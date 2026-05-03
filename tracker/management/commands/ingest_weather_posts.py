from __future__ import annotations

import traceback

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from tracker.models import IngestionRun, TrackedPost
from tracker.services.openai_score import score_post
from tracker.services.twitter_fetch import fetch_recent_weather_posts


class Command(BaseCommand):
    help = (
        "Fetch recent X posts (Singapore weather query), store new rows, "
        "and classify sentiment via OpenAI. Intended to run hourly via scheduler."
    )

    def handle(self, *args, **options):
        run = IngestionRun.objects.create()
        try:
            tweets = fetch_recent_weather_posts(settings.WEATHER_POST_FETCH_N)
            run.posts_fetched = len(tweets)

            new_count = 0
            scored = 0
            pv = settings.SENTIMENT_PROMPT_VERSION

            for tw in tweets:
                obj, created = TrackedPost.objects.update_or_create(
                    tweet_id=tw.tweet_id,
                    defaults={
                        "text": tw.text,
                        "author_username": tw.author_username,
                        "author_id": tw.author_id,
                        "tweet_created_at": tw.tweet_created_at,
                        "raw_payload": tw.raw,
                    },
                )
                if created:
                    new_count += 1

                if obj.sentiment_score is None:
                    s, meta = score_post(obj.text)
                    obj.sentiment_score = s
                    obj.openai_model = meta.get("model", settings.OPENAI_MODEL)
                    obj.prompt_version = pv
                    obj.analyzed_at = timezone.now()
                    obj.save(
                        update_fields=[
                            "sentiment_score",
                            "openai_model",
                            "prompt_version",
                            "analyzed_at",
                        ]
                    )
                    scored += 1

            run.posts_new = new_count
            run.posts_scored = scored
            run.success = True
            run.message = "OK"
        except Exception as exc:
            run.success = False
            tb = traceback.format_exc()
            msg = f"{exc}\n\n{tb}"
            # Avoid echoing env secrets if they ever appear in tracebacks
            run.message = msg[:8000]
            self.stderr.write(run.message)
        finally:
            run.finished_at = timezone.now()
            run.save(
                update_fields=[
                    "finished_at",
                    "success",
                    "posts_fetched",
                    "posts_new",
                    "posts_scored",
                    "message",
                ]
            )

        if not run.success:
            raise CommandError(
                "Ingestion failed. Check stderr and the latest IngestionRun in admin."
            )
