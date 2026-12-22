# Roadmap

**Deadline: 26 Dec 2026, 11:59 PM IST.** Late submissions are not scored. The live link must stay up until 31 Jan 2027. ([rules](https://acciojob.com/aiopen/rules))

## 1. Milestones

| # | Milestone | Done when | Day |
|---|---|---|---|
| 1 ✅ | Repo skeleton, database, seed | 120 + 3,000 rows match the source; rerun changes nothing | 22 |
| 2 ✅ | Auth, profiles, eval token | Two tokens give two isolated users | 22 |
| 3 ✅ | Search, menu, cart, guardrails, preview, place, track, cancel | Guardrail tests pass for every diet and allergen | 23 |
| 4 ✅ | MCP server, 8 tools, rate limits, **first deploy** | A remote MCP client completes an order over HTTPS | 23–24 |
| 5 ✅ | Genie agent | Multi-turn examples from the brief work | 24 |
| 6 ✅ | Eval suite | At least 25 intents run (target 40), real results saved | 24–25 |
| 7 ✅ (online; full order in an incognito window still to check) | Web app | Full order in an incognito window | 25 |
| 8 | Fixes, README, walkthrough prep | Fresh-clone setup works | 26 |

Deploying at milestone 4 rather than the end is deliberate: hosting problems are the most likely cause of a missed deadline. If time runs short, cut in this order: animations, order history page, signup polish. Never cut guardrail tests, the eval suite or the deploy.

## 2. Requirement traceability

| Requirement | Component | Milestone | Proof |
|---|---|---|---|
| Fresh user per eval token | Commerce auth | 2 | `test_accounts` |
| Cart and order isolation | Commerce repositories | 2, 3 | `test_accounts`, `test_orders` |
| Eight MCP tools, typed | MCP server | 4 | `test_mcp_server` |
| Bearer auth on `/mcp` | Token verifier | 4 | `test_mcp_server` |
| Confirmation rules | Confirmations | 3 | `test_orders` (expired, reused, stale, wrong user, parallel) |
| Diet and allergen safety | `domain/safety` | 3 | `test_safety`: every dish × diet × allergen combination |
| Fresh confirmation above ₹2,000 | Confirmations | 3 | `test_orders` (2,000 and 2,001) |
| Closed restaurants refused | Order service | 3 | `test_safety`: all 9 closed restaurants |
| ETA = prep + travel | `domain/eta` | 3 | `test_catalogue`, `test_orders` |
| Lifecycle and cancel rules | `domain/lifecycle` | 3 | `test_orders` |
| Injection resistance | MCP output, agent gate | 4, 5 | 8 dataset cases plus planted ones |
| Streaming, traces, live cart | Agent, web | 5, 7 | Manual and browser check |
| Address in the profile | Commerce accounts, orders | 8 | `test_usual_and_address` |
| "Swap the paneer for something less spicy" | Agent gate | 8 | `test_swap`, extra request 106 |
| "Your usual" (good to have) | `/api/me/usual`, agent | 8 | `test_usual_and_address`, `test_tracking_and_usual` |
| Pushed order tracking (good to have) | `/api/orders/{id}/events` | 8 | `test_tracking_and_usual` |
| Hinglish (bonus) | Agent limits and intent | 8 | `test_limits`, extra request 107 |
| Eval of 25+ intents, 7 metrics | `evals/` | 6 | Saved results file |
| HTTPS, public, incognito | Deploy | 4, 7 | Checklist in README |

## 3. Decisions

All five defaults were accepted on 22 Dec 2026. The official brief, received the same day, does not contradict any of them.

| # | Question | Default | Risk |
|---|---|---|---|
| D1 | Should `open_hours` block orders, or only `is_open`? | `is_open` always blocks. Outside `open_hours`: warn only, switchable by setting | If graders test R001 at 2 AM IST, blocking on hours would fail us. The dataset README mentions only `is_open` |
| D2 | A user in Vijayawada, which has no restaurants? | Token works. Search says the city is not served. Adding by dish id works with an out-of-area warning | The official example uses this city, and automated tests use R001 and D0001 in Bengaluru. Blocking could fail them; a real service would block |
| D3 | Order above the profile budget? | Allow after a second confirmation | Graders may expect a hard refusal |
| D4 | First `place_order` above ₹2,000? | Returns `reconfirmation_required` and a new id | Graders may expect a different signal |
| D5 | Intents that cannot be met (5, 6, 15, 20, 29, 34) | Say so and offer a safe alternative | None known |

## 4. What I need from you

**Before milestone 1**

1. ~~The official Round 2 brief~~, received 22 Dec.
2. **Neon account** (neon.com, free): create a project in the region nearest your host, for example Singapore. Copy the connection string into `.env`. Neon also replaces a local database, since Docker is not installed.

**Before milestone 4**

3. **An empty public GitHub repo**, created after 21 Dec as the rules require.
4. **Render account** (render.com). The free tier sleeps after 15 idle minutes, which can time out graders. Paying for an always-on instance until 31 Jan is recommended; check the current price.
5. **Vercel account** (free) for the web app.

**Before milestone 5**

6. **One LLM API key**, with a spend limit set:

| Option | Price per 1M tokens (in / out) | Notes |
|---|---|---|
| Claude Haiku 5.5 (recommended) | $0.10 / $0.50 | platform.claude.com. Needs paid credit |
| Gemini 3.8 Flash | $0.75 / $3.75, doubling on 1 Jan 2027 | aistudio.google.com. Has a free tier with request limits, shown in AI Studio |

Prices checked 22 Dec 2026. We will test the choice on the eval suite rather than assume.

Never paste keys or passwords into chat. Put them in `.env`, which Git ignores.

## 5. Git

Commits are made under the owner's name, one per tested milestone. From milestone 3, the AI assistant runs the Git commands on request. Rules that matter:

- Graders read the history, so commit after each milestone, with real timestamps. Do not backdate or squash.
- Before committing, read the diff and be able to explain it.
- The rules allow any AI tools, but ask where you used them. Keep the README's AI disclosure accurate, whatever the contributor list shows.
