# Product Scanner + Review Aggregator — Project Plan

Working title: `scanscout` (rename freely)

---

## What this is

A mobile app that scans a product and returns a single summary page aggregating
what the internet says about it: reviews and ratings from multiple sources,
health/safety notes, how well it works, scam signals, and (later) price
comparison and real-world usage photos.

This document is the source of truth. It is written to be committed to the repo
so the coding agent (Cursor / Claude Code) can read it directly instead of you
pasting chat text.

---

## How to use this document

The loop for each phase:

1. Read the phase. Pay attention to the two callout types below.
2. Make sure you personally understand anything marked 🧠 **UNDERSTAND** before
   moving on. That's the stuff an interviewer will poke at, or that will break
   silently if you don't get it.
3. When you hit a 🔀 **→ CURSOR** marker, switch to Cursor and give it that
   phase's goal + the files/context named. Let it build the slice.
4. Review what it produced. Do not merge code you can't explain.
5. When Cursor gets stuck or hits a design fork, bring the specific problem back
   to the planning chat, resolve it, then hand the resolution back to Cursor.

Callout legend:

- 🧠 **UNDERSTAND** — concept you must own yourself.
- 🔀 **→ CURSOR** — switch tools now; build this slice.

Golden rule: build one **vertical slice at a time** — a thin path that works
end-to-end — not the whole app at once.

---

## Tech stack

- Mobile: React Native (Expo)
- Backend: FastAPI (Python)
- Database: PostgreSQL (add `pgvector` extension in the visual-search phase)
- Cache / queue broker: Redis
- Async jobs: Celery + Redis (or FastAPI BackgroundTasks to start)
- LLM: your choice (Anthropic / OpenAI) for summarization + sentiment
- Local dev: Docker Compose (Postgres + Redis)

---

## Accounts / API keys to set up first

Do this before Phase 1 so you're not blocked mid-build:

- Reddit — create a "script" app at reddit.com/prefs/apps → client id + secret.
- Google Cloud — enable YouTube Data API v3 → API key.
  - 🧠 **UNDERSTAND**: the free quota is ~10,000 units/day and a search costs
    ~100 units, so roughly 100 searches/day. Fine for a project; cache results
    so you don't burn quota re-scanning the same product.
- LLM provider — one API key. This costs money per call, so caching matters.
- (Later phases) SerpAPI (prices), UPCitemdb or Barcode Lookup (non-food barcodes).

Keep all keys in a `.env` file that is git-ignored. Never commit secrets.

---

## MVP scope (LOCKED)

**Barcode → product lookup → Reddit + YouTube reviews → LLM-summarized card.**

Visual search, price comparison, health data, and usage photos are explicitly
**out of MVP** and live in "Later phases."

🧠 **UNDERSTAND — the big MVP constraint**: Open Food Facts only covers food and
grocery items. So the MVP works great when you scan a cereal box, not a lamp.
Two honest options:
- (a) Demo the MVP on food products. Clean and free. Recommended for v1.
- (b) Add UPCitemdb (limited free tier) for broader barcode coverage. More
  moving parts. Defer to a later phase.

The build order below assumes option (a).

---

## Build order

### Phase 0 — Scaffolding

Goal: an empty-but-running backend and local infra.

- FastAPI skeleton with a `/health` endpoint that returns `{"status": "ok"}`.
- `docker-compose.yml` running Postgres + Redis locally.
- `.env` handling (pydantic-settings), `.gitignore`, `requirements.txt`.
- Repo structure: `app/` (routers, models, services), `tests/`.

🧠 **UNDERSTAND**: why Postgres/Redis run in Docker Compose (reproducible local
env, no polluting your machine), and how your app reads config from `.env`.

🔀 **→ CURSOR**: hand it this phase. Scaffolding is exactly what the agent is
good at. Prompt it with the stack list and this structure.

Done when: `docker compose up` starts everything and `/health` responds.

---

### Phase 1 — Barcode → product (headless, no mobile yet)

Goal: `GET /product/{barcode}` returns a normalized product.

- Call Open Food Facts for the barcode.
- Map the messy OFF response into a clean `Product` model:
  `barcode, name, brand, image_url, categories, raw` (keep `raw` for later).
- Persist to Postgres; on repeat scans, serve from DB (don't re-fetch).
- Test entirely through the auto-generated Swagger UI (`/docs`) or curl.

🧠 **UNDERSTAND**: your `Product` data model and *why you normalize* — you never
want the rest of the app depending on OFF's raw field names. This model is the
contract everything else builds on.

🔀 **→ CURSOR**: build the endpoint, the SQLAlchemy model, and the OFF client
service. Give it a sample OFF JSON response so it maps fields correctly.

Done when: scanning a real food barcode via `/docs` returns a clean product and
a second call serves it from the DB.

---

### Phase 2 — Review aggregation + summary

Goal: given a product, gather opinions and return a structured summary.

- Reddit via PRAW: search the product name, pull top posts/comments.
- YouTube via Data API: find review videos; pull transcripts with
  `youtube-transcript-api`.
- Feed the raw text to the LLM → structured summary:
  `overall_sentiment, star_ratings_by_source, pros[], cons[],
  representative_quotes[], scam_signals`.
- This is slow, so:
  - Run aggregation as a **background job** (start with FastAPI BackgroundTasks;
    move to Celery if you want the stronger resume signal).
  - **Cache** the finished summary in Redis keyed by barcode, with a TTL.

🧠 **UNDERSTAND** (three things, all interview bait):
1. Why aggregation must be async — a scan can't block 10s while you scrape.
2. Your caching strategy — what's cached, the key, the TTL, cache-invalidation.
3. LLM structured output — you're prompting for strict JSON and parsing it;
   handle the case where the model returns malformed JSON.

🔀 **→ CURSOR**: build the Reddit service, the YouTube service, the summarizer
service, and wire them into a job. Hand it your desired summary JSON schema so
the LLM prompt targets the right shape.

Done when: a scan kicks off a job and, once done, `/product/{barcode}/summary`
returns the structured summary; a second request is served from cache.

---

### Phase 3 — Mobile app (Expo)

Goal: the actual scan → card experience.

- Expo app with `expo-camera` / barcode scanner.
- On scan: call your backend, show a loading state while the job runs, then
  render the summary card (ratings, pros/cons, quotes).

🧠 **UNDERSTAND**: camera permissions flow, and the scan → API-call → poll/await
→ render loop. This is the demo everyone sees, so own it.

🔀 **→ CURSOR**: build the Expo screens and the API client. Point it at your
running backend URL.

Done when: you can physically scan a food product and see its summary card.

**This is your first demoable, resume-worthy slice. Ship it before adding more.**

---

### Later phases (post-MVP, pick based on time)

Each is a self-contained slice; add them one at a time.

- **Visual search** (the "Google Lens" part, for non-barcoded items like your
  IKEA lamp example): CLIP/SigLIP/DINOv2 embeddings + `pgvector` ANN search
  against an indexed catalog. Highest ML signal; also the most work (you need a
  catalog to match against).
- **Price comparison** (your "big one"): SerpAPI Google Shopping / UPC price
  APIs. 🧠 **UNDERSTAND**: *online* price comparison is very doable; *true local
  nearby* pricing is a stretch — few retailers expose local inventory APIs.
  Promise online, treat local as a bonus.
- **Health / safety**: openFDA + Open Food Facts nutrition flags. Surface
  *cited* data; don't have the LLM invent "causes cancer" verdicts — that's a
  liability trap.
- **Usage photos** ("IKEA-style" real-world images): image search / Reddit image
  posts for the product.
- **Broader barcodes**: add UPCitemdb to cover non-food items.

---

## Definition of done (MVP)

Scan a food product → get a summary card with multi-source ratings, pros/cons,
and representative quotes, backed by an async job and Redis caching, from an
Expo app talking to a FastAPI backend.

---

## Key risks / caveats

- **OFF is food-only** — MVP demos on groceries; broaden later.
- **API quotas** — YouTube especially; cache to avoid burning it.
- **LLM cost + reliability** — cache summaries; handle malformed JSON output.
- **Scraping vs. ToS** — prefer official APIs (Reddit, YouTube). Don't scrape
  Quora; skip or defer.
- **Local pricing** — likely infeasible; don't over-promise it.
- **Scope creep** — the full vision is large. Ship Phases 0–3 first. Resist
  building four half-features instead of one that works.

---

## Skills this demonstrates (for the resume)

Mobile dev, REST API design, async job queues, Redis caching, multi-source API
integration, structured LLM use, and (later phases) vector search / embeddings.
