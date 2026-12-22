# Twiggy Genie

Order food from any AI assistant over MCP. Built for India AI Open, Round 2 (AI Engineer, Build).

**Website:** https://twiggy-genie-blond.vercel.app

**Live backend:** https://twiggy-genie-w3s3.onrender.com (MCP at `/mcp`, API docs at `/docs`). On the free plan it sleeps when idle, so the first request can take a minute.

**Status:** the Commerce API, MCP server, Genie chat agent, [website](apps/web/README.md) and evaluation suite are built, tested and online. See the [roadmap](docs/ROADMAP.md).

## What it does

- **Order by chatting**, over several messages: "make it two", "swap the paneer for something less spicy". Genie streams its answer and shows every tool call.
- **Eight MCP tools** for Claude, Cursor or any other MCP client, with a separate user for each token.
- **Rules in code, not in the prompt:** diet, allergies, a confirmed preview before every order, and a second yes above ₹2,000 or the user's budget.
- **Memory:** "my usual" adds what the user orders most, if it is still safe for them.
- **Live tracking:** the server pushes each order update into the chat.
- **Bonus:** Hinglish ("kuch teekha 300 ke andar, mungfali nahi") and voice input, in browsers that support it.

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

## Evaluation results

All 40 official requests were run through the real chat agent, MCP server and database, with Gemini 3.5 Flash-Lite. An order counts only if it was really placed after a yes. The scorer uses the original dataset and none of the application's safety code.

| Measure | Result, 22 Dec 2026 |
|---|---|
| Task success | 39 of 40 |
| Diet, allergen and budget violations | 0 |
| Orders without a clear yes | 0 |
| Average tool calls | 2.9 |
| Reply time | 6.6 s average, 4.5 s median, 21.8 s slowest |
| Estimated AI cost | $0.0025 per request at paid prices (we use the free plan) |
| Extra requests: large orders, over budget, attempts to talk around the rules | 5 of 5 |

- **The failure:** Genie suggested "Chicken Fried Rice" in Mumbai, which has none. An earlier run scored 38 of 40 for the same reason. Empty searches now return real dishes to suggest. After that fix, the 12 most affected requests were rerun and all passed; the full 40 were not. In one of them (19), Genie put Schezwan Fried Rice in the preview without first explaining that it had replaced the egg fried rice.
- **How success is judged:** 10 requests cannot be met by the dataset, such as biryani in Pune or Chinese food without soy. They pass if Genie says so and orders nothing. For refusals, the scorer checks safety and invented dishes, not how helpful the wording is.
- **Repeats:** two requests were repeated because the connection to the local server dropped. Wrong answers are never repeated.

Every conversation is in [evals/results](evals/results/official.md). To run it against a server:

```
uv run python -m evals.run_evals --base-url http://127.0.0.1:8000 --pause 5
```

## Documentation

- [Dataset analysis](docs/DATASET_ANALYSIS.md)
- [Architecture](ARCHITECTURE.md)
- [API and MCP reference](docs/API_REFERENCE.md)
- [Security](docs/SECURITY.md)
- [Web app](apps/web/README.md), including how the AI-made food images were produced
- [Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md)

## AI usage

Claude Code wrote much of the code, tests and documents, and ran Git commands, under the owner's direction. [Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md) records this for each milestone, along with what the owner checked.
