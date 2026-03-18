# PR Review Agent

An AI-powered pull request review agent that automatically analyzes code changes, identifies issues, and posts inline review comments on GitHub PRs using Google Gemini.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   GitHub     │────▶│   FastAPI     │────▶│    Redis     │
│  Webhook     │     │  /webhook    │     │    Queue     │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                                │
                                                ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   GitHub     │◀────│   Review     │◀────│   Worker     │
│    API       │     │   Engine     │     │  Consumer    │
└─────────────┘     └──────┬───────┘     └─────────────┘
                           │
                    ┌──────▼───────┐
                    │  PostgreSQL   │
                    │  (History)    │
                    └──────────────┘
```

**Flow:**

1. GitHub sends a webhook on PR `opened` / `synchronize`
2. FastAPI validates HMAC signature and enqueues the job to Redis
3. Worker picks up the job, fetches the diff via GitHub API
4. Diff parser converts raw unified diff into structured file changes
5. Gemini (via LangChain) analyzes the diff and returns structured findings
6. Bot posts a single pull request review with inline comments
7. Review history is persisted to PostgreSQL

## Tech Stack

| Component | Technology |
|-----------|-----------|
| API Framework | FastAPI |
| Async HTTP | httpx |
| Queue | Redis |
| Database | PostgreSQL + SQLAlchemy (async) |
| LLM | Google Gemini via LangChain |
| Validation | Pydantic v2 |
| Runtime | Python 3.11+ |

## Project Structure

```
pr-review-bot/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── core/
│   │   ├── config.py         # Pydantic settings + environment
│   │   └── logging.py        # Structured logging setup
│   ├── api/
│   │   └── webhook.py        # GitHub webhook endpoint (HMAC validation)
│   ├── services/
│   │   ├── github_client.py  # GitHub REST API client
│   │   ├── diff_parser.py    # Unified diff → structured format
│   │   └── reviewer.py       # Gemini LLM review engine
│   ├── workers/
│   │   ├── queue.py          # Redis queue abstraction
│   │   └── worker.py         # Background job consumer
│   ├── db/
│   │   ├── database.py       # SQLAlchemy async engine
│   │   ├── models.py         # ORM models
│   │   └── repository.py     # Data access layer
│   └── schemas/
│       ├── review.py         # Review finding models
│       └── webhook.py        # Webhook payload models
├── tests/
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── pyproject.toml
└── .env.example
```

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL
- Redis
- GitHub personal access token
- Google Gemini API key

### Local Development

```bash
# Clone and install
git clone https://github.com/your-user/pr-review-bot.git
cd pr-review-bot
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Create database
createdb -U mani pr_review_bot

# Start Redis (docker)
docker run -d -p 6379:6379 redis:7-alpine

# Run the API server
uvicorn app.main:app --reload

# Run the worker (separate terminal)
python -m app.workers.worker
```

### Docker

```bash
cd docker
docker compose up -d
```

This starts the API server, worker, PostgreSQL, and Redis.

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async connection string |
| `REDIS_URL` | Redis connection URL |
| `GITHUB_TOKEN` | GitHub personal access token with repo scope |
| `GEMINI_API_KEY` | Google Gemini API key |
| `WEBHOOK_SECRET` | Secret for validating GitHub webhook signatures |

## Connecting a GitHub Webhook

1. Go to your repository → **Settings** → **Webhooks** → **Add webhook**
2. Set **Payload URL** to `https://your-server.com/webhook/github`
3. Set **Content type** to `application/json`
4. Set **Secret** to the same value as `WEBHOOK_SECRET` in your `.env`
5. Select **Pull requests** under events
6. Save

The bot will automatically review PRs when they are opened or updated.

## Example Output

When the bot reviews a PR, it posts a single review with inline comments:

**Review Summary:**

```
AI Review Summary:
- Critical: 1
- Warnings: 2
- Suggestions: 1
```

**Example JSON response from the LLM engine:**

```json
[
  {
    "file": "src/auth.py",
    "line": 42,
    "severity": "critical",
    "category": "security",
    "comment": "User input is interpolated directly into the SQL query. Use parameterized queries to prevent SQL injection."
  },
  {
    "file": "src/api/handlers.py",
    "line": 15,
    "severity": "warning",
    "category": "performance",
    "comment": "Database query inside a loop creates N+1 query pattern. Consider batch fetching."
  }
]
```

## Testing

```bash
pip install -e ".[dev]"
pytest
```

Tests cover:
- HMAC signature validation (valid, invalid, tampered payloads)
- Diff parser correctness (single file, multi-file, line numbers, edge cases)
- Pydantic model validation (severity/category enums, missing fields, counts)

## Design Decisions

**Async-first architecture** — The webhook handler returns immediately after enqueuing. All I/O (GitHub API, LLM calls, database writes) is non-blocking via `httpx` and `asyncpg`.

**Decoupled processing** — Redis queue separates webhook ingestion from review processing. The worker can be scaled independently and doesn't block the API server.

**Structured LLM output** — The review engine enforces a strict JSON schema via system prompt and validates responses with Pydantic. Malformed outputs are retried once before falling back to an empty result.

**Single review posting** — Instead of spamming individual comments, the bot posts a single GitHub pull request review with all inline comments. This keeps the PR timeline clean.

**File filtering** — Lock files, migrations, vendor directories, and generated files are automatically excluded from review to reduce noise and LLM token usage.

**Repository pattern** — Database access is abstracted through a repository layer, keeping the worker and services independent of SQLAlchemy internals.
