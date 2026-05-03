from django.contrib import admin

from .models import IngestionRun, TrackedPost


@admin.register(TrackedPost)
class TrackedPostAdmin(admin.ModelAdmin):
    list_display = (
        "tweet_id",
        "author_username",
        "sentiment_score",
        "tweet_created_at",
        "analyzed_at",
    )
    list_filter = ("sentiment_score",)
    search_fields = ("tweet_id", "text", "author_username")


@admin.register(IngestionRun)
class IngestionRunAdmin(admin.ModelAdmin):
    list_display = (
        "started_at",
        "finished_at",
        "success",
        "posts_fetched",
        "posts_new",
        "posts_scored",
    )
    readonly_fields = (
        "started_at",
        "finished_at",
        "success",
        "posts_fetched",
        "posts_new",
        "posts_scored",
        "message",
    )
