# Twiggy Genie

Order food from any AI assistant over MCP. Built for India AI Open, Round 2 (AI Engineer, Build).

**Status:** in progress. Milestones 1 to 3 of 8 are done: the full Commerce API, with search, carts, guardrails and orders. The MCP server, agent and website come next. See the [roadmap](docs/ROADMAP.md).

## Set up

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.12 if missing, and a PostgreSQL database such as a free [Neon](https://neon.com) project.

1. Copy `.env.example` to `.env` and set `DATABASE_URL`.
2. Install, create the tables and load the dataset:

```
uv sync
uv run alembic -c services/commerce-api/alembic.ini upgrade head
uv run twiggy-seed
```

3. Start the API, then open http://127.0.0.1:8000/docs

```
uv run uvicorn commerce_api.main:app --reload
```

## Get an evaluation token

Each call creates a new, separate user.

```
curl -X POST http://127.0.0.1:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet": "veg", "allergens": ["peanuts"], "city": "Vijayawada", "budget": 500}'
```

Send the token as `Authorization: Bearer <token>`, for example to `GET /api/me`.

## Checks

```
uv run pytest
uv run ruff check .
uv run mypy
```

Tests start their own local PostgreSQL and never use `DATABASE_URL`. The first run is slower because it creates that server.

## Documentation

- [Dataset analysis](docs/DATASET_ANALYSIS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API and MCP reference](docs/API_REFERENCE.md)
- [Security](docs/SECURITY.md)
- [Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md)

## AI usage

Claude Code assisted with dataset analysis, design documents, code and tests.
