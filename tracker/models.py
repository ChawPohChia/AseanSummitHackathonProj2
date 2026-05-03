from django.db import models


class TrackedPost(models.Model):
    """X post stored with OpenAI sentiment (0=very negative … 9=very positive; 4=neutral)."""

    tweet_id = models.CharField(max_length=32, unique=True, db_index=True)
    text = models.TextField()
    author_username = models.CharField(max_length=255, blank=True, default="")
    author_id = models.CharField(max_length=32, blank=True, default="")
    tweet_created_at = models.DateTimeField(
        db_index=True,
        help_text="When the post was created on X (UTC from API, stored aware).",
    )
    fetched_at = models.DateTimeField(auto_now_add=True)
    raw_payload = models.JSONField(default=dict, blank=True)

    sentiment_score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="0–9 inclusive; 4 is neutral.",
    )
    openai_model = models.CharField(max_length=128, blank=True, default="")
    prompt_version = models.CharField(max_length=64, blank=True, default="")
    analyzed_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-tweet_created_at"]
        indexes = [
            models.Index(fields=["tweet_created_at", "sentiment_score"]),
            models.Index(fields=["analyzed_at", "sentiment_score"]),
        ]

    def __str__(self) -> str:
        return f"{self.tweet_id}: score={self.sentiment_score}"


class IngestionRun(models.Model):
    """One execution of the ingest management command (safe diagnostics, no secrets)."""

    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    success = models.BooleanField(default=False)
    posts_fetched = models.PositiveIntegerField(default=0)
    posts_new = models.PositiveIntegerField(default=0)
    posts_scored = models.PositiveIntegerField(default=0)
    message = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"IngestionRun {self.started_at} ok={self.success}"
