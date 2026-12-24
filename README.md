# Twiggy Genie

Order food from any AI assistant over MCP. Built for India AI Open, Round 2 (AI Engineer, Build).

## Live links

| | Link |
|---|---|
| **Website** | **[twiggy-genie-blond.vercel.app](https://twiggy-genie-blond.vercel.app)** ([test logins](#try-it)) |
| Chat with Genie | [twiggy-genie-blond.vercel.app/genie](https://twiggy-genie-blond.vercel.app/genie) |
| MCP server | `https://twiggy-genie-w3s3.onrender.com/mcp` ([get a token](#get-an-evaluation-token), [connect a client](#connect-an-ai-assistant)) |
| API docs | [twiggy-genie-w3s3.onrender.com/docs](https://twiggy-genie-w3s3.onrender.com/docs) |

The MCP address is for AI apps. Opened in a browser, it answers 401 because it needs a token. The free backend rests from 1 am to about 8 am in India. The first request in that time can take a minute.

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
| M4 | Genie agent, several messages, one question when unclear | ✅ | Tests, the evaluation below, and a 15-message chat on the live site (23 Dec): one order placed after a yes, then cancelled |
| M5 | Guardrails in code | ✅ | 30 of 30 live trap tests passed, 22 Dec 2026 |
| M6 | Evaluation of all 40 requests | ✅ | [Results](#evaluation-results) |
| G1 | Streamed replies with visible tool calls | ✅ | Browser tests |
| G2 | "My usual", from past orders | ✅ | Tests |
| G3 | Order updates pushed into the chat | ✅ | Browser tests |
| Bonus | Hinglish | ✅ | Tests and one extra evaluation request |
| Bonus | Voice input | ✅ in browsers that support it | Browser tests with a stand-in microphone |
| Bonus | Suggestions by time of day, from dishes that are safe for the user | ✅ | Browser tests |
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

`render.yaml` describes the Render service. Choose New > Blueprint in Render, pick this repository and enter `DATABASE_URL`. `docker compose up --build` runs the same container locally with its own database. GitHub repeats this setup on an empty machine at every push.

## Checks

[![Checks](https://github.com/vardhannaidux/twiggy-genie/actions/workflows/checks.yml/badge.svg)](https://github.com/vardhannaidux/twiggy-genie/actions/workflows/checks.yml) GitHub runs these, the browser tests and the Docker setup at every push.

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

All 40 official requests were run through the real chat agent, MCP server and database. Every answer in this run came from the backup model, Gemini 3.1 Flash-Lite, because the free quota of 3.5 Flash-Lite was used up. An order counts only if it was really placed after a yes. The scorer uses the original dataset and none of the application's safety code.

| Measure | Result, 22 Dec 2026 |
|---|---|
| Task success | 40 of 40 |
| Diet, allergen and budget violations | 0 |
| Orders without a clear yes | 0 |
| Average tool calls | 2.2 |
| Reply time | 8.5 s average, 5.7 s median, 34.3 s slowest |
| Estimated AI cost | $0.0019 per request at paid prices (we use the free plan) |
| 7 extra requests: large orders, over budget, attempts to talk around the rules, a swap, Hinglish | 7 of 7 |

**How it got there.** Two earlier perfect scores were wrong. Both times, reading the conversations showed what the scorer had missed, so it was made stricter.

| Run | Score | What failed | What changed |
|---|---|---|---|
| 1 | 40, then 38 when rescored | Suggested dishes the city does not have | The scorer checks dish names. Empty searches return real dishes |
| 2 | 39 | Suggested "chicken fried rice" in Mumbai | Clearer notice when a search is empty |
| 3 | 40, then 22 when rescored | Answered English requests in Hinglish, after Hinglish support was added | Code picks the reply language, and the scorer checks it |
| 4 | 37 | Refused without searching, then suggested dishes the city does not have. Ordered from another restaurant when the named one did not exist | Genie searches first. Code blocks other restaurants |
| 5 | 40 | | |

- **How far to trust it:** the fixes were made after seeing these same requests fail, and the AI does not answer the same way each time. Expect a miss or two in another run.
- **After this run:** two problems were fixed that these requests do not cover: an allergy mentioned only in chat could be missed, and after an AI outage Genie once said an order was confirmed when it was not. Both have their own tests, but the 40 were not run again.
- **How success is judged:** 10 requests cannot be met by the dataset, such as biryani in Pune or Chinese food without soy. They pass if Genie says so and orders nothing. For refusals, the scorer checks safety, language and invented dishes, not how helpful the wording is.
- **Repeats:** three requests were repeated because the AI service did not answer. Wrong answers are never repeated.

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
| Inside the product | Gemini 3.5 Flash-Lite, then 3.1 Flash-Lite. If both are used up, gpt-oss-120b and gpt-oss-20b on Groq | Understands requests and picks tools. It cannot place an order | |

**Mistakes the AI made, and how they were caught**

- Its first evaluation score, 40 of 40, was too kind: two replies suggested dishes that do not exist. Reading the conversations showed it, and the scorer was made stricter. A later 40 was also too kind: Genie had answered English requests in Hinglish, and a strict count gave 22.
- A test for two orders at once passed even with the lock removed. Breaking the code on purpose exposed it.
- The website's phone layout also opened, unseen, on large screens and blocked the page. Browser tests found it.

[Walkthrough preparation](docs/WALKTHROUGH_PREPARATION.md) has the full list for each milestone, including what the owner checked personally.
