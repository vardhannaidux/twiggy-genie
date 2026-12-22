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
