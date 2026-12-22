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

## Try it

Open the [website](https://twiggy-genie-blond.vercel.app) and sign up, or use a test login. The password for all three is `twiggy-demo-2026`.

| Email | Diet | Allergies | City | Budget |
|---|---|---|---|---|
| `demo-veg@example.com` | Veg | Peanut | Hyderabad | ₹500 |
| `demo-jain@example.com` | Jain | None | Delhi | ₹600 |
| `demo-nonveg@example.com` | Non-veg | Shellfish | Bengaluru | ₹2,500 |

These accounts are public and shared, so other visitors may see or change their carts and orders. Do not enter real details. Food, payments and deliveries are simulated.

## Feature status

| | Feature | Status | How it was checked |
|---|---|---|---|
| M1 | Sign-up, login, profile, one owner per cart and order | ✅ | Tests; user separation also attacked live |
| M2 | Search, menus, carts, order lifecycle, closed restaurants | ✅ | Tests against the original dataset |
| M3 | MCP server with eight tools and the confirmation rule | ✅ | Live with MCP Inspector and the Python SDK. Claude Desktop and Cursor: not checked yet |
| M4 | Genie agent, several messages, one question when unclear | ✅ | Tests and the evaluation below |
| M5 | Guardrails in code | ✅ | 30 of 30 live trap tests passed, 22 Dec 2026 |
| M6 | Evaluation of all 40 requests | ✅ | [Results](#evaluation-results) |
| G1 | Streamed replies with visible tool calls | ✅ | Browser tests |
| G2 | "My usual", from past orders | ✅ | Tests |
| G3 | Order updates pushed into the chat | ✅ | Browser tests |
| Bonus | Hinglish | ✅ | Tests and one extra evaluation request |
| Bonus | Voice input | ✅ in browsers that support it | Browser tests with a stand-in microphone |
| Bonus | Suggestions by time of day | Partly: Genie is told the time and may use it | Not measured |
| Bonus | Group orders, weather suggestions | Not built | |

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

First get a token from the live server (above, with `https://twiggy-genie-w3s3.onrender.com` as the address). Put it in place of `TOKEN`, keeping the word `Bearer` and the space.

**Cursor:** put this in `.cursor/mcp.json` in your home folder.

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-genie-w3s3.onrender.com/mcp",
      "headers": { "Authorization": "Bearer TOKEN" }
    }
  }
}
```

**Claude Desktop:** if Settings > Connectors > Add custom connector shows "Request headers", use the address above and the header `Authorization`. Otherwise use the `mcp-remote` bridge, which needs [Node.js](https://nodejs.org). Open Settings > Developer > Edit Config, add this, then quit and reopen the app. On macOS use `"command": "npx"` and leave out `"/c", "npx"`.

```json
{
  "mcpServers": {
    "twiggy": {
      "command": "cmd",
      "args": ["/c", "npx", "-y", "mcp-remote", "https://twiggy-genie-w3s3.onrender.com/mcp", "--header", "Authorization:${AUTH}"],
      "env": { "AUTH": "Bearer TOKEN" }
    }
  }
}
```

The bridge was tested by a script that placed an order on a local server. Other clients are in the [reference](docs/API_REFERENCE.md#4-connecting-a-client).

## Deploy

`render.yaml` describes the Render service. Choose New > Blueprint in Render, pick this repository and enter `DATABASE_URL`. `docker compose up --build` runs the same container locally with its own database; this has **not been tested yet**.

## Checks

```
uv run pytest
uv run ruff check .
uv run mypy
```

Tests start their own local PostgreSQL and never use `DATABASE_URL`. The first run is slower because it creates that server.

**Live trap tests** attack a running server through MCP: hidden instructions, unsafe dishes, budget tricks, old or stolen confirmations, five orders at once, and other people's orders. They create test users and simulated orders. `LIVE_SLOW=1` adds a five-minute wait for a confirmation to expire.

```
LIVE_URL=https://twiggy-genie-w3s3.onrender.com uv run pytest tests/live
```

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

## AI usage log

AI wrote most of this project. The owner directed it, chose between options and approved the results.

| Part | AI tool | What the AI did | What the owner did |
|---|---|---|---|
| Plan and architecture | Claude Code | Read the brief and dataset, proposed the design and trade-offs | Set the requirements, accepted the five open decisions |
| Commerce API, MCP server, agent | Claude Code | Wrote the code, database migrations and tests | Gave the task for each milestone, created the hosting and AI accounts |
| Website | Claude Code | Designed and wrote it, with its browser tests | Gave the design brief, asked for changes |
| Food images | Qwen-Image, FLUX.1 Kontext, Google Gemini | Made the images. Claude Code wrote the prompts | Made the six Gemini images, approved every image used |
| Evaluation and trap tests | Claude Code | Wrote and ran them, read the conversations, fixed what failed | Asked for the traps to be tested on the live server |
| Documents | Claude Code | Wrote them, including this log | Asked for them |
| Git | Claude Code | Ran the commits and pushes in the owner's name, when work was tested | Told it to |
| Inside the product | Gemini 3.5 Flash-Lite, then 3.1 Flash-Lite as backup | Understands requests and picks tools. It cannot place an order | |

**Mistakes the AI made, and how they were caught**

- Its first evaluation score, 40 of 40, was too kind: two replies suggested dishes that do not exist. Reading the conversations showed it, and the scorer was made stricter.
- A test for two orders at once passed even with the lock removed. Breaking the code on purpose exposed it.
- The website's phone layout also opened, unseen, on large screens and blocked the page. Browser tests found it.

[Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md) has the full list for each milestone, including what the owner checked personally.
