# Architecture

Status: the Commerce API, MCP server and agent are built (milestones 1 to 5). The rest is the agreed design. See ROADMAP.md.

## 1. System

```mermaid
flowchart LR
  subgraph Clients
    W[Genie web app<br/>Next.js on Vercel]
    X[Claude, Cursor,<br/>MCP Inspector, graders]
  end
  subgraph Backend[One container, one public HTTPS origin]
    A[Genie agent<br/>/agent]
    M[MCP server<br/>/mcp]
    C[Commerce API<br/>/api]
  end
  D[(PostgreSQL<br/>Neon)]
  L[LLM provider]
  W -->|SSE| A
  W -->|login, live cart| C
  A -->|MCP over Streamable HTTP| M
  A --> L
  X -->|MCP + bearer| M
  M -->|HTTP + same bearer| C
  C --> D
  A -->|conversations only| D
```

| Component | Owns | Must not |
|---|---|---|
| Commerce API | Every business rule and guardrail, all commerce data | Know about MCP or LLMs |
| MCP server | Tool schemas, auth check, mapping to the Commerce API | Touch the database or re-implement rules |
| Genie agent | Conversation state, LLM loop, confirmation gate | Call the Commerce API to order; it uses MCP like any outside client |
| Web app | Display and user actions | Decide safety |

**Key idea:** guardrails live in one place, the Commerce API. Claude, Cursor, Genie and a raw script all hit the same checks, so no client can skip them.

## 2. Stack

| Choice | Why | Rejected |
|---|---|---|
| Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic | One typed language for API, MCP and agent | Node backend: a second set of models |
| Official `mcp` SDK 2.x (`MCPServer`) | Current stable line. Serves both 2026-07-28 and older handshake clients on one endpoint | v1 `FastMCP` tutorials: that import no longer exists in 2.x |
| PostgreSQL on Neon | Row locks and constraints are needed for safe ordering. Free plan does not expire | SQLite: weak concurrency. Render free Postgres: deleted after 30 days, before 31 Jan |
| Hand-written agent loop with explicit states | Small, testable, explainable line by line. The confirmation gate is plain code | LangGraph: adds a framework to explain for a single loop |
| LLM behind a small adapter | Gemini today, chosen by the owner for its free tier. `LLM_MODELS` lists models to try in order. Another provider needs one new class | Hard-coding one vendor |
| Next.js, TypeScript, Tailwind, shadcn/ui on Vercel | Fast to build, streaming support. GSAP runs on the home page only, so chat stays light | A video hero: heavier, and it cannot follow the scroll |

**Why one container?** The three services are separate packages that only talk over HTTP. Running them in one container gives graders a single base URL and costs one instance instead of three. They can be split by changing `COMMERCE_API_URL` and `MCP_URL`. The trade-off is that they scale and fail together. Run one worker, because rate limits are counted in process memory. `deploy/app.py` joins the services; the MCP server still reaches the Commerce API over HTTP, inside the container.

## 3. Repository

```
apps/web/                     Next.js UI
services/commerce-api/        routers -> services -> repositories; domain/ holds pure rules
services/mcp-server/          tools, token verifier, commerce HTTP client
services/genie-agent/         state machine, LLM adapters, MCP client
packages/shared/              enums, error codes, API models used by all three
deploy/                       Dockerfile, combined ASGI entry point
dataset/original/             untouched official data
evals/   tests/   scripts/   docs/
```

`domain/` (diet, allergens, budget, ETA, order states) is pure functions with no database or HTTP, so guardrails can be tested exhaustively and fast.

## 4. Database

```mermaid
erDiagram
  users ||--|| profiles : has
  users ||--o{ auth_tokens : has
  users ||--|| carts : has
  users ||--o{ orders : places
  users ||--o{ conversations : has
  restaurants ||--o{ dishes : offers
  restaurants ||--o{ orders : receives
  carts ||--o{ cart_items : contains
  dishes ||--o{ cart_items : in
  users ||--o{ confirmations : previews
  confirmations ||--o| orders : allows
  orders ||--|{ order_items : contains
  orders ||--|{ order_events : logs
  conversations ||--o{ messages : contains
```

| Table | Main columns |
|---|---|
| `users` | id, email (unique, null for eval users), password_hash, is_eval, created_at |
| `profiles` | user_id, diet, allergens[], unverified_allergens[], budget, city, address |
| `auth_tokens` | token_hash (unique), user_id, expires_at, revoked_at |
| `restaurants` | id, name, city, cuisine, description, lat, lng, rating, opens_at, closes_at, is_open, price_band |
| `dishes` | id, restaurant_id, name, veg_type, jain_friendly, spice_level, allergens[], price, prep_minutes, rating |
| `carts` | user_id (key), restaurant_id, **version** |
| `cart_items` | user_id + dish_id (key), quantity, added_at |
| `confirmations` | id_hash (key), user_id, cart_version, total, stage, expires_at, consumed_at |
| `orders` | id, user_id, restaurant_id, status, total, delivery_address, prep_minutes, travel_minutes, simulation_speed, placed_at, confirmation_hash (**unique**) |
| `order_items` | order_id, dish_id, name, unit price and quantity snapshot |
| `order_events` | order_id + status (key), at |
| `conversations`, `messages` | user_id, state, constraints, pending preview; role, content, tool trace |

Money is integer rupees. The unique `orders.confirmation_hash` means even a code bug cannot create two orders from one confirmation.

## 5. Authentication

1. `POST /api/eval/token`, signup or login creates a random 256-bit token. Only its SHA-256 hash is stored.
2. Every request sends `Authorization: Bearer <token>`.
3. The MCP server's `TokenVerifier` asks the Commerce API who the token belongs to. Bad token: HTTP 401 before any tool runs.
4. The user id always comes from the token, never from a tool argument. So one user cannot name another's cart or order.

Opaque tokens instead of JWTs: they can be revoked at once, and there is no signing key to leak. Cost: one indexed lookup per request. The MCP server forwards the user's token to the Commerce API; this is acceptable only because both are one trust domain and the token is issued for both.

**No OAuth.** The MCP specification describes OAuth for signing in. The brief asks for a per-user bearer token, so the server checks tokens itself and does not advertise an OAuth server. Clients must let you set a request header.

## 6. Order confirmation

```mermaid
sequenceDiagram
  participant U as User
  participant G as Agent
  participant M as MCP
  participant C as Commerce API
  G->>M: preview_order
  M->>C: POST /api/orders/preview
  C->>C: re-check diet, allergens, open, budget
  C-->>G: summary + confirmation_id (5 min)
  G->>U: show summary, wait
  U->>G: explicit confirm (a new turn)
  G->>M: place_order(confirmation_id)
  M->>C: POST /api/orders
  C->>C: one transaction: lock cart, verify id, re-check rules
  alt total over 2000 or over budget, first time
    C-->>G: reconfirmation_required + new confirmation_id
    G->>U: ask again, showing the amount
  else
    C-->>G: order PLACED, cart emptied
  end
```

`place_order` accepts an id only if it matches a stored hash, belongs to this user, matches the current cart **version**, has not expired and has not been used. Any cart or profile change raises the version, which invalidates earlier ids. Consumption is a conditional update under a row lock, so two simultaneous calls cannot both succeed.

**Honest limit:** a server cannot prove a human saw the preview. An outside client could call both tools by itself. We reduce this by marking `place_order` as destructive so clients prompt the user, by stating the rule in the tool description, and by the second confirmation on large orders. In Genie the limit does not apply; see below.

## 7. Agent

```mermaid
stateDiagram-v2
  [*] --> GATHERING
  GATHERING --> GATHERING: search, menu, cart, question
  GATHERING --> AWAITING_CONFIRMATION: preview_order ok
  AWAITING_CONFIRMATION --> GATHERING: user changes something
  AWAITING_CONFIRMATION --> AWAITING_CONFIRMATION: reconfirmation required
  AWAITING_CONFIRMATION --> ORDERED: user confirms, code calls place_order
  ORDERED --> GATHERING: new request
```

- **The LLM is never given `place_order`.** After the user presses Confirm, or types a clear yes while a preview is pending, ordinary code calls the MCP tool. The confirmation id is removed from what the LLM sees. Injected text cannot place an order, because the model has no way to do it.
- **Constraints are stored, not remembered.** Budget, time limit, diet and things to avoid are read from messages by plain code (`limits.py`) and saved per conversation. Every search, cart change and preview is checked against them. Softer wishes such as spice level are left to the AI. Chat can tighten the profile, never loosen it. "I'm fine with peanuts today" gets directed to profile settings.
- **References** such as "make it two" resolve against the live cart. If the cart is empty, the agent asks.
- **Limits:** at most 10 tool calls and a timeout per turn. Tool errors go back to the model as structured codes so it can recover.
- **AI outages:** if a model fails or is slow, the next one takes over, and each gets a second chance. A half-written answer is withdrawn.
- **Closing the page** does not stop a turn. It finishes in the background and is saved.
- **Trace:** each tool call streams to the UI as an event with name, arguments, duration and result summary.

**Asking or acting.** The agent asks one question when a request names no dish, cuisine, taste, price or time, when "make it two" has nothing to refer to, or when what was asked for does not exist. Otherwise it acts, up to the preview. Code decides the important stops, not the AI: a total above a limit stated in chat returns to the user as a question, and an order always waits for a yes.

**Memory.** Each message starts with the user's most ordered dishes from `GET /api/me/usual`, so "my usual" works in a new conversation. Dishes that have become unsafe or closed are left out. The memory is the order history itself, not something the AI wrote down.

**Hinglish.** Limits, things to avoid and a yes are recognised in English and Hinglish ("300 ke andar", "mungfali nahi", "haan kar do"). "Haan do" means "yes, two", so it is not taken as a plain yes.

## 8. ETA and order lifecycle

`ETA = max(prep_minutes in cart) + ceil(haversine_km × 1.3 / 25 km/h × 60)`

Dishes cook in parallel, so we take the longest prep time. The road factor and speed are configurable assumptions.

Lifecycle: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, plus `CANCELLED` from PLACED or ACCEPTED only.

Every stage time is fixed when the order is placed: accepted after 15 seconds, preparing after 60 seconds, then cooking and travel run `SIMULATION_SPEED` times faster than real time (10 by default, so a 30-minute order takes about 4 minutes). The first minute is never sped up, so there is always time to cancel.

**Live updates.** `GET /api/orders/{id}/events` pushes each change to the browser. The server knows when the next stage is due, so it sleeps until then instead of asking the database again and again.

`domain/lifecycle.py` works out the status from those times and the clock. Reading or cancelling an order records any stages reached since the last look, each with the time it was due. There is no background worker: it would keep the free Neon database awake, and nobody could tell the difference, because a status only matters when someone reads it.

## 9. Trade-offs to be ready to explain

| Decision | Gain | Cost |
|---|---|---|
| Single-restaurant cart | One clear ETA and order | No combined orders |
| Rules only in the Commerce API | No client can bypass them | An extra HTTP hop per tool call |
| Reject unknown allergens | Safe | Some users cannot order |
| Raw descriptions withheld from models | Injection has no way in | Model cannot quote them |
