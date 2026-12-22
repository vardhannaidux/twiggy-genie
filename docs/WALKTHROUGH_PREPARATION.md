# Walkthrough preparation

Updated at each milestone. **"What I verified" is for you to fill in, truthfully, after doing it.**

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
