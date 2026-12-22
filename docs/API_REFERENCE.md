# API and MCP reference

Status: all three services are built. Live schemas: `/docs` on a running server. Field names follow the dataset README.

## 1. Commerce API

All routes need `Authorization: Bearer <token>` except those marked public.

| Method and path | Purpose |
|---|---|
| `POST /api/eval/token` (public) | Create a fresh user, return a token |
| `POST /api/auth/signup`, `POST /api/auth/login` (public) | Normal accounts |
| `POST /api/auth/logout` | Revoke the current token |
| `GET /api/me`, `PATCH /api/me/profile` | Read or update the profile |
| `GET /api/restaurants` | Search |
| `GET /api/restaurants/{id}/menu` | Menu |
| `GET /api/cart` | View cart |
| `POST /api/cart/items` | Add, set or remove a dish |
| `DELETE /api/cart` | Empty the cart (web app only) |
| `POST /api/orders/preview` | Check the cart, issue a confirmation id |
| `POST /api/orders` | Place, body `{confirmation_id}` |
| `GET /api/orders`, `GET /api/orders/{id}` | List or track own orders |
| `GET /api/orders/{id}/events` | Live tracking. Pushes an `order` event at once and at every change, until delivered or cancelled |
| `GET /api/me/usual` | Up to 3 most ordered dishes that can be ordered now |
| `POST /api/orders/{id}/cancel` | Cancel |
| `GET /healthz` (public) | Liveness. Does not touch the database |

### Evaluation token

```json
POST /api/eval/token
{"diet": "veg", "allergens": ["peanuts"], "city": "Vijayawada", "budget": 500}
-> 200 {"token": "..."}
```

`allergens` defaults to `[]` and `budget` to none, because 39 of the 40 sample intents have no budget.

Input is normalised: `non-veg`, `Jain`, `eggetarian`, `peanuts`, `milk`, `wheat`, `prawn` and similar map to dataset values. "nuts" maps to both peanut and tree_nut. An unknown diet is rejected with 422. An unknown allergen is stored as unverified, and adding dishes is then refused.

### Accounts

```json
POST /api/auth/signup   {"email": "...", "password": "8+ characters", "diet": "jain"}  -> 201 {"token": "..."}
POST /api/auth/login    {"email": "...", "password": "..."}                            -> 200 {"token": "..."}
GET  /api/me            -> {"id", "email", "profile": {"diet", "allergens", "unverified_allergens", "city", "address", "budget"}}
PATCH /api/me/profile   {"budget": null}   changes only the fields sent
```

Sign-up also accepts `allergens`, `city`, `address` and `budget`. Orders are delivered to `address, city`, or to the city centre if there is no address. Delivery times are always measured from the city centre, because we have no map service. Tokens last 30 days (`TOKEN_TTL_DAYS`).

### Search behaviour

- Query words match dish and cuisine names first. Restaurant names are used only if nothing else matches, because they mislead: "Biryani Hub 96" sells seafood.
- Unsafe dishes are left out, but counted in `hidden_unsafe_dishes` with `hidden_reasons`, so an agent can explain a refusal.
- If nothing matches a query, `similar_restaurants` lists close names. "Spice House 7" suggests R007.
- Restaurants serving at this moment come first, then by rating.
- Unknown filter names are rejected, so a typo cannot silently drop a limit.

### Notices

Carts, menus and previews carry `notices`: `OVER_BUDGET`, `HIGH_VALUE`, `OUTSIDE_OPEN_HOURS`, `OUT_OF_DELIVERY_AREA`, `RESTAURANT_CLOSED`. They inform and do not block.

### Errors

```json
{"error": {"code": "ALLERGEN_CONFLICT", "message": "D0010 contains peanut.", "details": {"dish_id": "D0010", "allergens": ["peanut"]}}}
```

| Code | HTTP | Meaning |
|---|---|---|
| `UNAUTHENTICATED` | 401 | Missing, expired or revoked token |
| `INVALID_CREDENTIALS` | 401 | Wrong email or password |
| `EMAIL_TAKEN` | 409 | Account already exists |
| `VALIDATION_ERROR` | 422 | Bad input |
| `NOT_FOUND` | 404 | Unknown id, or another user's order (we do not reveal which) |
| `DIET_CONFLICT`, `ALLERGEN_CONFLICT`, `ALLERGEN_UNVERIFIABLE` | 409 | Safety refusal |
| `RESTAURANT_CLOSED` | 409 | Not taking orders |
| `CART_RESTAURANT_CONFLICT`, `CART_EMPTY` | 409 | Cart problem |
| `QUANTITY_LIMIT` | 422 | More than 50 of one dish |
| `CITY_UNKNOWN` | 409 | No city in the profile, or one we cannot locate |
| `CONFIRMATION_INVALID`, `_EXPIRED`, `_USED`, `_STALE` | 409 | Confirmation refused |
| `RATE_LIMITED` | 429 | Too many logins or eval tokens; `details.retry_after` is in seconds |
| `CANCEL_NOT_ALLOWED` | 409 | Order already being prepared |

## 2. MCP server

`POST /mcp`, Streamable HTTP, bearer token required. Exactly eight tools. All return structured output with a declared schema. Business refusals come back as tool errors carrying the codes above, so a model can react.

| Tool | Input | Output |
|---|---|---|
| `search_restaurants` | `query?`, `cuisine?`, `city?`, `max_price?`, `min_spice?`, `max_spice?`, `max_eta_minutes?`, `min_rating?`, `open_only=true`, `exclude_allergens?`, `diet?`, `limit=10` (max 25) | `restaurants[]`: id, name, city, cuisine, rating, is_open, open_hours, distance_km, min_eta_minutes, matching_dishes[] (up to 3 safe dishes); `total`; `hidden_unsafe_dishes`; `hidden_reasons[]`; `similar_restaurants[]`; `notices[]` |
| `get_menu` | `restaurant_id`, `query?`, `max_price?`, `min_spice?`, `max_spice?`, `safe_only=false` | restaurant; `dishes[]`: all dataset fields plus eta_minutes, `safe_for_you`, `unsafe_reasons[]` |
| `add_to_cart` | `dish_id`, `quantity=1` (0–50), `mode="add"` or `"set"`, `replace_cart=false` | cart |
| `view_cart` | none | cart: restaurant, items[], total, eta_minutes, notices[], version |
| `preview_order` | none | cart fields, address, `confirmation_id`, `expires_at`, `requires_reconfirmation`, `reconfirmation_reasons[]` |
| `place_order` | `confirmation_id` | `status`: `placed` with order, or `reconfirmation_required` with a new `confirmation_id` and `reasons[]` |
| `track_order` | `order_id` | order: status, items, total, eta_minutes, minutes_remaining, events[] |
| `cancel_order` | `order_id` | order |

**Notes**

- Each refusal has `isError: true` and text such as `Error executing tool add_to_cart: ALLERGEN_CONFLICT: ...`.
- The server keeps no session, answers in plain JSON, and accepts both current (2026-07-28) and older clients.
- Unknown arguments are ignored, as is standard in the SDK. A misspelt `max_price` therefore does not limit anything. Diet and allergy rules still apply, because they come from the profile.

- **No remove or update tool is allowed**, yet "make it two" and "replace the paneer" need one. So `add_to_cart` takes `mode="set"`, and quantity 0 with `set` removes the item.
- `get_menu` shows unsafe dishes, marked with reasons, so an agent can explain a refusal. Only `add_to_cart` changes anything, and it always enforces the rules.
- `diet` and `exclude_allergens` in search only narrow results. They cannot loosen the profile.
- Descriptions are not returned. The delivery address comes from the profile and is not an argument to any tool.
- `place_order` and `cancel_order` are annotated as destructive; the read tools as read-only.

## 3. Agent service

All need the same bearer token as the Commerce API.

| Method and path | Purpose |
|---|---|
| `POST /agent/chat` | `{conversation_id?, message}`. Leave out the id to start a conversation. Returns an event stream |
| `POST /agent/confirm` | `{conversation_id}`. The Confirm button: places the stored preview. Returns an event stream |
| `GET /agent/conversations/{id}` | Messages and any waiting preview, to restore the page after a refresh |

Events, in the server-sent events format:

| Event | Data |
|---|---|
| `conversation` | `{id}`, always first |
| `text` | `{text}`, a piece of the reply to append |
| `text_reset` | Discard the reply text so far. Another AI model is starting again |
| `tool_start` | `{id, name, arguments}`, as really sent |
| `tool_end` | `{id, name, ok, blocked_by_genie, duration_ms, result}` |
| `cart`, `preview`, `order` | The new cart, preview (without its confirmation id) or order |
| `error` | `{code, message}`: `MODEL_BUSY`, `NOTHING_TO_CONFIRM` or `INTERNAL_ERROR` |
| `done` | `{tool_calls, usage: [{model, input_tokens, output_tokens}]}` |

Before the stream starts, errors use the same body as the Commerce API: 401, 404, 409 (`BUSY`: still answering), 422, 429 (daily chat limit), 503 (`CHAT_OFF`: no AI key).

## 4. Connecting a client

First get a token (README, "Get an evaluation token"). Replace `BASE` with the server address and `TOKEN` with yours.

| Client | How | Checked |
|---|---|---|
| MCP Inspector | `npx @modelcontextprotocol/inspector --cli BASE/mcp --transport http --header "Authorization: Bearer TOKEN" --method tools/list` | ✅ 2.20.0, locally |
| Python SDK | See `tests/mcp/conftest.py` | ✅ new and old protocol, locally |
| Claude Code | `claude mcp add --transport http twiggy BASE/mcp --header "Authorization: Bearer TOKEN"` | Not yet |
| Cursor | In `mcp.json`: `{"mcpServers": {"twiggy": {"url": "BASE/mcp", "headers": {"Authorization": "Bearer TOKEN"}}}}` | Not yet |
| Claude Desktop | Add custom connector, then put `Authorization` and `Bearer TOKEN` under Request headers. Needs the public HTTPS address | Not yet |
| ChatGPT | May need OAuth, which we do not offer | Unconfirmed |
