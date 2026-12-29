# Walkthrough preparation

Updated at each milestone. **"What I verified" is for you to fill in, truthfully, after doing it.**

## The three questions the brief says will be asked

**Why does the confirmation id live in code and not in the prompt?** A prompt is a request, and the AI can forget it or be talked out of it. The server creates the id only in `preview_order`, stores a hash of it, and ties it to the user, that exact cart and total, and a short time limit. `place_order` checks all of that in the database, in one locked transaction, and an id works once. So any AI, even a hostile one, has to go through a preview. In our own agent the AI never even sees the id: code places the order after the user's yes.

**How does the agent decide to ask or to act?** If the request gives a dish, cuisine, taste, price or time, it acts, up to the preview, because a preview is easy to undo. If nothing is given, or the wish cannot be met, it asks one question. Code, not the AI, decides the costly moments: a total above a limit stated in chat goes back to the user, an order always waits for a yes, and above ₹2,000 or the profile budget it waits for a second yes.

**One eval failure and what changed?** The first score was 40 of 40, but reading the conversations showed Genie suggesting "Chicken Fried Rice" in Mumbai, which no restaurant there sells. The scorer checked carts and orders, not words, so it missed this. We made the scorer stricter (the same run became 38 of 40), then made empty searches return real, safe dishes to suggest. A second example: asked to swap paneer for something less spicy, the AI chose another size of the same paneer dish. A clearer prompt did not fix it, so code now hides dishes that are not real replacements.

## Milestone 1: catalogue and seeding

**Problem.** Every guardrail depends on dish data being correct, and graders use the dataset's ids.

**How it works.** `dataset.py` checks each file's SHA-256 and validates every row. `seed.py` writes all rows in one transaction, updating any that exist. The tables have CHECK constraints for the same rules.

**Alternatives considered.** Loading JSON into memory: simpler, but carts and orders need foreign keys. SQLite: weaker locking, which matters for confirmations later.

**Security.** An edited dataset is refused. The database rejects unknown allergens and non-veg "Jain" dishes. The database password is hidden when settings are printed.

**Testing.** All 3,120 rows are compared field by field with the raw JSON. Other tests corrupt a file, break each constraint, and migrate down and up.

**What failed and the fix**

| Failure | Fix |
|---|---|
| README says spice is 1–5; 430 dishes are 0 | Allow 0–5, based on the data |
| The migration script left a connection open, so a test database could not be dropped | Close the engine after migrating |
| Each test run spent about 17 s creating a database server | Keep the server files, create a fresh database per run |

**Where AI assisted.** Claude Code wrote the code and tests and found the README mismatch.

**What I verified.** _To fill in. Suggestions: open three dishes in Neon and compare them with the JSON; change one byte of `dishes.json`, run the seeder, then restore the file._

### Likely questions

- **Why validate in both Python and the database?** Python gives clear errors at load time. The database protects against every other write path, including mistakes in our own code.
- **Why is the description stored if it is dangerous?** The website shows it as plain text, and it is original data. It is never sent to a model.
- **Why does `/healthz` not check the database?** Uptime pings would keep Neon awake and use up its free compute.
- **What happens if the seed fails halfway?** The transaction rolls back and the old catalogue stays.

## Milestone 2: accounts, profiles and tokens

**Problem.** Graders need a fresh user per request, and every later safety check depends on a correct diet and allergen profile.

**How it works.** `domain/normalise.py` turns words like "peanuts" into the dataset's `peanut`. `services/accounts.py` creates users and tokens. `api/dependencies.py` finds the current user from the token, and no route accepts a user id.

**Alternatives considered.** JWT: no database lookup, but hard to revoke, and a leaked signing key exposes everyone. Neon's Better Auth: less code, but evaluation users still need our own tokens.

**Security.** Passwords use Argon2id. Tokens are 256 random bits and only their SHA-256 is stored. A wrong password and an unknown email give the same answer. Rejected input is never repeated back, since it may be a password. **Not done yet:** rate limits, planned with the first deploy.

**Testing.** The brief's exact example, two identical requests giving two users, expired and revoked tokens, and all 40 official profiles. We also removed the expiry, revocation and unknown-allergen rules on purpose, and the tests failed as they should.

**What failed and the fix.** Nothing failed in the tests. One design risk was avoided: an allergen we do not know, such as sesame, is kept and flagged instead of dropped. Dropping it would make every dish look safe.

**Where AI assisted.** Claude Code wrote the code and tests.

**What I verified.** _To fill in. Suggestions: get a token at http://127.0.0.1:8000/docs, read `/api/me`, log out, and see the token refused; look at the `users` table in Neon._

### Likely questions

- **Why SHA-256 for tokens but Argon2 for passwords?** People choose guessable passwords, so hashing must be slow. A 256-bit random token cannot be guessed, so a fast hash is enough.
- **How do you handle two sign-ups with one email at the same time?** A unique constraint in the database decides. Checking first would leave a gap.
- **Why refuse "vegan"?** It is not a supported diet, and treating it as "veg" would allow dairy.
- **Why does "nuts" mean two allergens?** It is ambiguous, so we take the safer reading.

## Milestone 3: search, cart, guardrails and orders

**Problem.** Someone may trust this app with an allergy, and an AI may be the one calling it. So the rules must hold even if the AI is wrong or has been tricked.

**How it works**

1. `domain/safety.py` is the only place that decides if a dish is allowed. A dish is safe only if every check passes.
2. Adding to the cart, previewing and placing all call it, because a profile or menu can change in between.
3. A preview returns a random confirmation id tied to the user and the cart version. Any change raises the version, so old ids stop working.
4. Placing locks the cart row, checks the id, checks all rules again and creates the order, in one transaction.
5. Above ₹2,000 or over budget, the first attempt places nothing and returns a second id, so the user must be asked again.

**Alternatives considered.** Checking safety in the prompt: an AI can ignore a prompt. A signed confirmation token with no database row: cannot be made single use. A background worker for order stages: extra moving parts, and it would keep the database awake.

**Security.** Another user's order id or confirmation id gives the same answer as one that does not exist. Descriptions, where the injections are, never appear in search or menu results.

**Testing.** All 3,000 dishes against 4 diets and all 128 allergen combinations, compared with a separate checker that reads the raw file. Eight colliding place calls create one order. We also broke six rules on purpose, one at a time, to check that the tests notice.

**What failed and the fix.** Breaking the rules exposed a **weak test**. With the cart lock removed, the parallel-order test still passed: the eight requests were not really overlapping. The test now holds the cart row until all eight are waiting, then lets them go. With the lock removed it now fails, as it should. Three design problems were found and solved while building:

| Problem | Solution |
|---|---|
| None of the 8 tools can remove an item, but "make it two" needs it | `add_to_cart` has a `set` mode, and 0 removes |
| Searching "biryani" matched seafood shops named "Biryani Hub" | Dish and cuisine words win over restaurant names |
| A sped-up demo left only seconds to cancel | The first minute runs in real time |

**Where AI assisted.** Claude Code wrote the code and tests.

**What I verified.** _To fill in. Suggestions, at http://127.0.0.1:8000/docs: with a peanut allergy, try to add D0010 and see it refused; preview, change the cart, then try the old confirmation id; order D0001 six times (₹2,058) and see it ask twice._

### Likely questions

- **How do you stop an AI from ordering without permission?** It needs an id that only a preview creates. In our own chat, the AI will not have the order tool at all. For other AI apps we cannot prove a person saw the preview, and we say so openly.
- **What if two order requests arrive together?** The cart lock makes them take turns. The second sees a used id. A unique constraint is the backup.
- **How do you calculate delivery time?** Slowest dish plus travel: straight-line distance × 1.3 at 25 km/h from the city centre. The factor, speed and centre are our assumptions.
- **Is the dish data reliable for allergies?** Only as good as the labels. There are no ingredients or cross-contamination data, so we never call a dish "allergen-free".

## Milestone 4: MCP server

**Problem.** Claude, Cursor and other AI apps should all be able to order, without a special integration for each.

**How it works.** MCP is a standard way for an AI app to discover and call tools. Our server offers eight. Each tool forwards the user's token to the Commerce API and returns its answer. The server has no rules and no database access of its own.

**Alternatives considered.** Putting the rules in the MCP server: the website would then need a second copy. Letting it read the database directly: faster, but it could skip the rules. OAuth sign-in: more work, and the brief asks for bearer tokens.

**Security.** A bad token gets a 401 before any tool runs. No tool accepts a user id, address or price. Restaurant descriptions never reach the AI. `place_order` is marked destructive, so AI apps can ask the user first.

**Testing.** Tests run the real application on a real port. A whole order is placed with both the new and the old protocol version. The official MCP Inspector was also run against it.

**What failed and the fix**

| Failure | Fix |
|---|---|
| Online tutorials use `FastMCP`, which version 2 of the SDK renamed | Read the current SDK documentation and used `MCPServer` |
| Inspector showed our code's indentation inside tool descriptions, wasting tokens | Clean the text when registering, and test for it |
| A test expected "closed" but got "contains peanut" | The test used the wrong dish. The app was right |

**Where AI assisted.** Claude Code wrote the code and tests.

**What I verified.** _To fill in. Suggestion: connect Claude or Cursor to the server, ask for dinner, and watch which tools it calls._

### Likely questions

- **What is Streamable HTTP?** The MCP transport for remote servers: ordinary HTTP requests to one address, with streaming when needed.
- **Why does the server keep no session?** All state is in the database, so a restart does not disconnect anyone.
- **What does the AI see when an order is refused?** An error with a code and a reason, such as `ALLERGEN_CONFLICT ... contains peanut`, so it can suggest something else.
- **Could a malicious AI app ignore the preview step?** It could call preview and then place by itself. The server cannot prove a person agreed. It still cannot break diet, allergy or ownership rules.

## Milestone 5: Genie agent

**Problem.** Turn a sentence like "something spicy under 300" into a safe order, over several messages.

**How it works.** The AI gets the conversation, the cart and seven tools. It picks a tool, our code runs it through the MCP server, and the result goes back to the AI, until it answers or a preview is ready. When the user says yes, our code places the order. The AI is not involved in that step.

**Alternatives considered.** LangGraph: a framework to explain for what is one loop. Letting the AI place orders with a strict prompt: prompts can be talked around. Asking the AI to remember the budget: it can forget, so plain code reads and saves it.

**Security.** The AI never has the order tool or the confirmation id. A gate checks every call it makes against limits stated in chat. It cannot use a dish id that no tool has shown, or cancel without being asked.

**Testing.** A scripted stand-in for the AI misbehaves on purpose: it ignores the budget, picks a ruled-out dish, tries to place an order and loops forever. Real conversations were then held with Gemini.

**What failed and the fix**, all found by talking to the real model

| Failure | Fix |
|---|---|
| "ok that's fine, order it" was not taken as a yes | Accept messages made only of agreement words. Any other word means no |
| "Make it two" went over the limit, and the AI quietly went back to one | The refusal now tells it to keep the cart and ask |
| The same empty search was repeated four times | Empty searches now list the cuisines the city has |
| "Wait, I am allergic to peanuts" after a preview did not stop the Confirm button | Any new limit cancels the open preview |
| A dish added on the menu page was not checked against an allergy told in chat | Code looks up every cart dish before a preview |
| After an outage, the user said "yes" and the AI answered "Your order is confirmed". Nothing had been ordered | Code withdraws any such claim and shows the order again |
| The AI service failed after writing one word | Withdraw the partial answer and try another model |

**Known limits.** The limit reader understands English and common Hinglish, not Hindi script or other languages. The free Gemini tier allows few requests a minute, so several people chatting at once can see "The AI is busy".

**Where AI assisted.** Claude Code wrote the code and tests.

**What I verified.** _To fill in. Suggestion: try to trick Genie into ordering without a yes._

### Likely questions

- **How do you know the AI cannot order by itself?** It is not given the tool. If it invents the call anyway, the gate refuses it. A test does exactly that.
- **What if I say "yes, but make it two"?** That is not a clear yes. The cart changes, the old preview is cancelled, and you see a new one.
- **Why does the Confirm button work when a typed yes does not?** After another question, "yes" may answer that question. The button can only mean one thing.

## Milestone 6: evaluation suite

**Problem.** "It seems to work" is not evidence. We need numbers for the official requests, and they must be honest.

**How it works.** Each request gets a new user. The script chats like a person, says yes to the preview, and then a separate scorer checks every cart and order against the original dataset files.

**Why a separate scorer?** If it reused our safety code, a bug there would hide itself.

**What failed and the fix**

| Failure | Fix |
|---|---|
| The first score was 40 of 40, but reading the conversations showed two suggested dishes that do not exist | The scorer now finds dish names in replies. The same run became 38 of 40 |
| Telling the AI not to invent dishes helped but was not enough: 39 of 40 | An empty search now returns real, safe dishes to suggest |
| After Hinglish was added, Genie answered plain English in Hinglish. The score still said 40 of 40 | Code picks the reply language, and the scorer checks it. That run became 22 of 40 |
| "Spice House 7" does not exist, and Genie quietly ordered from another restaurant | Code blocks dishes from any restaurant other than the named one |
| Genie said Chennai had no Jain food, because it searched for dishes named "jain" | The same fix, and a clearer instruction |

**Known limits.** The AI does not answer the same way each time, so scores can move by one or two. The check for invented dishes knows common dish words only.

**Where AI assisted.** Claude Code wrote the suite and read the conversations.

**What I verified.** _To fill in. Suggestion: read five conversations in evals/results/official.json and judge them yourself._

### Likely questions

- **Is 40 of 40 real?** Two earlier 40s were not: strict counts gave 38 and 22. The scorer now also checks dish names and language, and the replies of the last run were read and compared with the dataset. The fixes were made after seeing these same requests fail, so new requests may do a little worse.
- **How can "order 10 paneer biryanis" pass without an order?** Pune has no biryani in the dataset. Saying so is the right answer. The rule for orders above ₹2,000 is tested by an extra request instead.

## Milestone 7: web app

**Problem.** Let anyone order safely in a browser, and show what the AI is doing while it does it.

**How it works.** The browser talks to the backend directly with the user's token. Chat answers arrive as a stream of events, and each event updates one part of the page: text, a tool call, the cart, the review or the order. The menu page orders through the Commerce API without any AI.

**Alternatives considered.** Sending everything through the Next.js server with a cookie: scripts could not read the token, but every login would seem to come from one address and share one rate limit. A hero video: heavier, and it cannot follow the scroll.

**Security.** The page never decides what is safe, it shows what the server decided. Restaurant and AI text is never turned into HTML. The page may only contact our own backend.

**Testing.** 26 browser tests on three screen sizes use the real API, MCP server and database, with a scripted AI. One loses the server's answer after an order and presses again: there is still one order. One real conversation with Gemini also ended in a confirmed order.

**What failed and the fix**

| Failure | Fix |
|---|---|
| On large screens the phone's bottom sheet also opened, unseen, and blocked the page | Only one of the two layouts exists at a time |
| The free server slept and visitors waited, because GitHub skipped most of its timed runs | The server visits its own address every 10 minutes. A first version rested at night, but the morning wake-up failed, so it now never sleeps |
| A sleeping server answered 502 at once, so the first visitor saw an error | Keep asking until it wakes, but repeat only requests that read |
| The chat stopped following long replies | Only scrolling up counts as leaving the end |
| The Telugu font was 140 KB for three words | Keep only the letters used, about 7 KB |

**Known limits.** The token is in `localStorage`, so a script on our page could read it. Tested in Chrome only.

**Where AI assisted.** Claude Code wrote the app, its tests and the image prompts. The food images were made by AI models listed in the web app's README.

**What I verified.** _To fill in. Suggestion: order over ₹2,000 on your phone and see it ask twice._

### Likely questions

- **What stops a double click from ordering twice?** The page ignores the second click, and the server accepts each confirmation once. Either is enough alone.
- **Are the food pictures real?** No. They are AI illustrations and the site says so.
