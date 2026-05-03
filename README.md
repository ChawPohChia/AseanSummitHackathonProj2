# Singapore weather sentiment tracker (Django)

Django app that **read-only** ingests recent **X (Twitter)** posts about Singapore weather, scores each post with the **OpenAI** chat API on a **0–9** sentiment scale, stores results in **SQLite**, and shows a **dashboard** with bar charts for the **last 1 hour** and **last 24 hours** (post timestamps interpreted in **Asia/Singapore**).

## Prerequisites

- Python 3.11+ recommended
- An [OpenAI API key](https://platform.openai.com/)
- X API v2 **Bearer token** with access to **recent search** (developer portal)

## Setup

```powershell
cd d:\AseanSummitHackathonProj2
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env: set OPENAI_API_KEY, TWITTER_BEARER_TOKEN, and optionally WEATHER_POST_FETCH_N
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
```

## Run the web server

```powershell
.\venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ for the dashboard and http://127.0.0.1:8000/admin/ for stored posts and ingestion runs.

## Ingestion (hourly)

There is **no background worker** in this repo by default. Run the management command on a schedule (every hour):

```powershell
.\venv\Scripts\python.exe manage.py ingest_weather_posts
```

### Windows Task Scheduler (hourly)

1. Task Scheduler → **Create Task**
2. **Triggers**: Daily → repeat every **1 hour** for **1 day** (adjust as needed), enabled.
3. **Actions** → Start a program:
   - Program: `D:\AseanSummitHackathonProj2\venv\Scripts\python.exe`
   - Arguments: `manage.py ingest_weather_posts`
   - Start in: `D:\AseanSummitHackathonProj2`

Ensure the task runs under an account that can read your `.env` (same folder as `manage.py`).

### Linux / macOS (cron)

```cron
0 * * * * cd /path/to/AseanSummitHackathonProj2 && /path/to/venv/bin/python manage.py ingest_weather_posts >> /tmp/weather_ingest.log 2>&1
```

## Configuration

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | OpenAI authentication |
| `OPENAI_MODEL` | Model id (default `gpt-4o-mini`) |
| `TWITTER_BEARER_TOKEN` | X API v2 bearer token |
| `WEATHER_POST_FETCH_N` | Max posts to pull per run |
| `TWITTER_SEARCH_QUERY` | Optional override for recent search |
| `APP_TIME_ZONE` | Used with `TIME_ZONE` for Singapore windows (default `Asia/Singapore`) |
| `SENTIMENT_PROMPT_VERSION` | Stored on each analyzed post |

## Sentiment scale

- **0** — very unhappy / very negative (weather)
- **4** — neutral
- **9** — extremely happy / very positive

The dashboard bars are **counts of posts at each integer score 0–9** for posts whose **X creation time** falls in the window.

## Notes

- First version is **read-only** on X: search and store only; **no posting**.
- Ingestion errors are appended to `IngestionRun` with traceback text **truncated**; do not put API keys in env values that might get printed by other tools.
- SQLite file: `db.sqlite3` (gitignored).
