# Twiggy Genie

Order food from any AI assistant over MCP. Built for India AI Open, Round 2 (AI Engineer, Build).

**Status:** in progress. the Commerce API, the MCP server with its eight tools and the Genie chat agent work and are tested. The evaluation suite and website come next. Not deployed yet. See the [roadmap](docs/ROADMAP.md).

## Set up

Needs [uv](https://docs.astral.sh/uv/), which installs Python 3.12 if missing, and a PostgreSQL database such as a free [Neon](https://neon.com) project.

1. Copy `.env.example` to `.env` and set `DATABASE_URL`.
2. Install, create the tables and load the dataset:

```
uv sync
uv run alembic -c services/commerce-api/alembic.ini upgrade head
uv run twiggy-seed
```

3. Start the API and MCP server together. API docs are at http://127.0.0.1:8000/docs and MCP is at http://127.0.0.1:8000/mcp

```
uv run python -m deploy.serve
```

## Get an evaluation token

Each call creates a new, separate user.

```
curl -X POST http://127.0.0.1:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet": "veg", "allergens": ["peanuts"], "city": "Vijayawada", "budget": 500}'
```

Send the token as `Authorization: Bearer <token>`, for example to `GET /api/me`.

## Connect an AI assistant

Point any MCP client that supports request headers at `/mcp`, with `Authorization: Bearer <token>`. Steps for each client are in the [reference](docs/API_REFERENCE.md#4-connecting-a-client).

## Deploy

`render.yaml` describes the Render service. Choose New > Blueprint in Render, pick this repository and enter `DATABASE_URL`. `docker compose up --build` runs the same container locally with its own database; this has **not been tested yet**.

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

Claude Code wrote much of the code, tests and documents, and ran Git commands, under the owner's direction. [Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md) records this for each milestone, along with what the owner checked.
