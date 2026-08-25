# LeetScope

LeetScope turns a public LeetCode profile into an interview-readiness report: a
composite 0-100 score with a visible sub-score breakdown, topic-level
strong/developing/weak classification, a gap analysis against a target
company's frequently-tagged topics, an adaptive mock test drawn from your
weak spots, and a score history trend.

## Architecture

```
frontend/   Next.js 16 (App Router) + Tailwind + Recharts, plain client
            components that call the backend over fetch.
backend/    FastAPI. Layered so the LeetCode dependency stays isolated:

  app/ingestion/   LeetCode GraphQL client, response normalizer, manual-CSV
                   fallback, Redis cache. Routers never call the client or
                   normalizer directly -- only app/ingestion/service.py.
  app/scoring/     Pure functions: composite score (engine.py), the
                   20-topic taxonomy + mastery bucketing (topics.py), and
                   the resume-bullet generator (resume.py). No DB/network
                   access, fully unit-tested.
  app/recommendation/  Gap analysis (weak topics x company weights), pure
                   function, unit-tested.
  app/testgen/     Static problem selection (generator.py), the adaptive
                   difficulty controller (adaptive.py) -- deliberately split
                   into its own swappable module per the spec, in case a
                   fuller IRT/ELO model replaces the bounded step-adjustment
                   later -- and the spaced-repetition schedule
                   (spaced_repetition.py), also pure/unit-tested.
  app/profile_service.py / app/test_service.py / app/review_service.py
                   Orchestrate ingestion+DB+scoring, the test lifecycle, and
                   the review-queue persistence; routers call only these.
  app/models.py    SQLAlchemy models matching the schema below.
  app/routers/     Thin FastAPI route handlers.
  alembic/         Migrations (Postgres in production).
```

## Why the ingestion service is isolated

LeetCode has no official public API. The dashboard's live-fetch path calls
`leetcode.com/graphql` the same way LeetCode's own site does to render public
profile pages. That's an unofficial, internal endpoint with no stability
guarantee, so:

- `app/ingestion/leetcode_client.py` and `normalizer.py` are the *only* files
  that know its shape. If the schema changes, only they need updating.
- `app/ingestion/manual_import.py` produces the identical
  `NormalizedProfile` shape from a pasted CSV, so a live-fetch outage
  degrades to "ask the user to paste their stats" instead of a broken app.
- The GraphQL fields used (`submitStats`, `tagProblemCounts`,
  `userCalendar.submissionCalendar`, `userContestRanking`) were hand-verified
  against the live endpoint on 2026-08-25. Re-verify before relying on this
  in production, per the spec's own caution about this dependency.

## Scoring

`app/scoring/engine.py` implements the six weighted sub-scores from the
spec (volume/difficulty mix 25%, topic breadth 20%, contest performance 20%,
consistency 15%, submission quality 10%, target-company alignment 10%).
When a sub-score is unavailable (no contest history, no acceptance-rate data,
no target company set), its weight is redistributed proportionally across
the remaining active sub-scores rather than scored as zero -- this applies
uniformly to all three optional sub-scores, generalizing the spec's
alignment-redistribution example.

Topic mastery buckets: strong >= 0.8, developing 0.4-0.79, weak < 0.4, where
mastery = min(solved_in_topic / target_for_topic, 1.0).

## Adaptive test flow

Because adaptive difficulty only means something as a per-question
interaction, `POST /api/tests/generate` returns one question at a time and
`POST /api/tests/:testId/submit` takes a single answer, returning either the
next (freshly chosen) question or the final result -- not a fixed
pre-generated list submitted in bulk. The difficulty step-adjustment lives in
`app/testgen/adaptive.py` as its own module (correct+fast -> harder,
correct+slow -> hold, incorrect -> easier), separate from topic/problem
selection in `generator.py`, so a more rigorous model can replace just the
adjustment logic later.

## Resume bullets and the review queue

`GET /api/profile/:userId/resume-bullets` turns the latest snapshot + score
into up to 3 template-generated lines (volume/difficulty, contest rating,
strong topics, overall readiness) -- deterministic, not LLM-based, so it
works with zero API keys configured.

Every question answered incorrectly on a mock test is automatically
enqueued into that user's spaced-repetition queue
(`app/review_service.py`, hooked into `test_service.submit_answer`). It's a
Leitner-style schedule: `app/testgen/spaced_repetition.py` holds five boxes
at 1/3/7/14/30-day intervals -- a correct review advances a box, an
incorrect one resets to box 0, and falling off the last box marks it
mastered. `GET /api/review/:userId/queue` returns only items currently due;
`POST /api/review/:itemId/submit` grades one and reschedules it. The
frontend's `/review` page is a simple due-list with solved/still-stuck
buttons, mirroring the mock-test UI.

## Getting started

### Backend

Optional -- local Postgres + Redis via Docker (skip this to just use the
SQLite dev default):

```bash
docker compose up -d
```

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Defaults to a local SQLite file (`leetscope.db`) with tables created
automatically on startup -- no Postgres/Redis required to try it out. Redis
caching and the per-user fetch cooldown fail open (silently disabled) if
Redis isn't running.

For Postgres, set `DATABASE_URL` (see `.env.example`) and run migrations
instead of relying on the dev auto-create:

```bash
alembic upgrade head
```

Run the test suite (pure functions -- no DB/network needed):

```bash
python -m pytest -q
```

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # points at http://localhost:8000
npm run dev
```

Open `http://localhost:3000`. There's no real auth provider wired up (see
"Known limitations" below) -- the landing page collects an email, display
name, and LeetCode username, and calls `POST /api/users` to get-or-create a
user row.

## Environment variables (backend)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./leetscope.db` | SQLAlchemy connection string. Point at Postgres in production. |
| `REDIS_URL` | `redis://localhost:6379/0` | Profile cache + fetch cooldown. Missing Redis fails open. |
| `PROFILE_CACHE_TTL_SECONDS` | `1800` | How long a live fetch is cached before re-hitting LeetCode. |
| `FETCH_COOLDOWN_SECONDS` | `60` | Per-user cooldown on `/api/profile/fetch`. |
| `LLM_FEEDBACK_ENABLED` | `false` | Feature flag for the (unimplemented) natural-language feedback layer. |
| `ANTHROPIC_API_KEY` | unset | Only read if `LLM_FEEDBACK_ENABLED=true`. |

## Known limitations

- **No real OAuth.** NextAuth/Clerk/Auth0 wiring is not implemented --
  building that without real provider credentials would leave a stretch
  feature half-working. `POST /api/users` (get-or-create by email) is the
  integration point: wire a NextAuth provider on the frontend and call it
  from the `signIn` callback with the authenticated email; every other
  endpoint already keys off the resulting `user_id`.
- **Unofficial LeetCode API.** See "Why the ingestion service is isolated"
  above. If `leetcode.com/graphql` changes shape, ingestion requests will
  fail (falling back to the last cached snapshot, then to manual import) --
  only `app/ingestion/leetcode_client.py` and `normalizer.py` need fixing.
- **Curated, not scraped, company data.** `backend/app/data/companies_seed.json`
  is a hand-curated approximation (8 companies) based on publicly known
  company-wise topic emphasis, seeded into `companies` /
  `company_topic_weights` on backend startup. Treat it as a starting point to
  refresh periodically, not ground truth.
- **Small problem pool.** `backend/app/data/problems_seed.json` has ~119
  curated problems across the 20 topics x 3 difficulties -- enough to
  demonstrate the adaptive flow, not a full curriculum. Problem `problem_ref`
  slugs are derived from problem titles and link to
  `leetcode.com/problems/<slug>/`; a few may need manual correction.
- **Self-reported test grading.** The mock test has no code execution/judge
  integration -- the user marks each question "Solved it" / "Couldn't solve"
  themselves after opening it on LeetCode. This matches the project's scope
  (adaptive difficulty + gap-driven selection, not a judge).
- **`psycopg2-binary` and very new Python versions.** If `pip install` fails
  building `psycopg2-binary` from source, your Python version likely doesn't
  have a prebuilt wheel yet. This is a local dev environment issue, not a
  code issue -- standard deployment targets (Linux, Python 3.11-3.13) have
  wheels available. SQLite (the dev default) is unaffected either way.
- **Stretch features are not built.** AI mock-interview mode, peer
  leaderboard, and GitHub activity signal are out of scope for this pass,
  per the spec's own build-order guidance (core must be reliable before
  stretch work). Both should-have items -- the resume-bullet generator
  (`app/scoring/resume.py`, template-based, no LLM required) and the
  spaced-repetition review queue (`app/testgen/spaced_repetition.py` +
  `app/review_service.py`, Leitner-style boxes at 1/3/7/14/30 days) -- are
  implemented.

## Database schema

See `backend/app/models.py` for the SQLAlchemy source of truth and
`backend/alembic/versions/` for the migrations. Two deviations from the
spec's starting (§7) schema, both additive:

- `tests.num_questions` -- the per-question adaptive submit flow needs to
  know when a test is complete without the client re-sending that number on
  every call.
- `review_items` table (not in §7 at all) -- backs the spaced-repetition
  should-have, which the original schema didn't include a table for:
  `user_id`, `problem_ref`, `topic_name`, `box`, `mastered`,
  `next_review_at`, `created_at`, `last_reviewed_at`, unique on
  `(user_id, problem_ref)`.
