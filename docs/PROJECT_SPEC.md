# Product Scanner — Design & Roadmap

> A "scan a product → get a trustworthy decision page" app.
> This document captures the idea, architecture, tool selection (free-first),
> and a phased build plan. It is meant to be a living design doc.

---

## 1. Product vision

You point your phone at a product in a store (or scan its barcode). The app:

1. **Identifies** the exact product.
2. **Aggregates** what the world says about it from many sources.
3. **Synthesizes** it into one clean page so you can decide whether to buy.

### What the summary page shows

- **Cross-source ratings** — e.g. "3.5★ on Google, 4.0★ on retailer X," normalized.
- **Real user comments** — representative quotes pulled from Reddit, forums, YouTube.
- **Health / safety verdict** — additives, processing score, allergens, recalls,
  adverse-event reports; "is this secretly unhealthy?" flags.
- **Does it actually work** — weighted toward professionals / large reviewers.
- **Scam signals** — patterns of complaints, fake-review indicators.
- **"In-use" images** — like IKEA showing furniture in a real room (e.g. scan a
  lamp → see photos of it in someone's home).
- **Price comparison** — cheaper online alternatives (and, as a stretch, nearby).

---

## 2. Guiding decisions (the important ones)

These are the two decisions that most affect feasibility. Both are made
deliberately here.

### Decision A: Free-first, with paid behind a plug

The parts that demonstrate real engineering skill are **free/open-source**. Paid
APIs only meaningfully help two features (broad web aggregation and price
comparison), which are more product-polish than skill-demonstration. So:

- Build everything on free tiers / open-source to start.
- Put **every** external dependency behind a provider interface so a paid API is
  a one-file swap, never a rewrite. (This abstraction is itself resume-worthy.)

### Decision B: Start in ONE domain — packaged consumer goods

First target: **food, drinks, supplements, cosmetics / personal-care.**

Why this specific domain de-risks the whole project:

- **Free catalog is handed to you.** [Open Food Facts](https://world.openfoodfacts.org)
  / Open Beauty Facts are open, barcode-keyed databases of millions of products
  with images, ingredients, and metadata. Building a catalog is otherwise the
  single hardest, slowest part.
- **Free authoritative health data.** Nutri-Score / NOVA / additives / allergens
  (Open Food Facts) + recalls & adverse events ([openFDA](https://open.fda.gov)).
  The "is this unhealthy / a scam" headline feature is *richest exactly here*.
- **Barcodes are near-universal** on packaged goods → a rock-solid identification
  fast-path, with visual embeddings as the impressive fallback.

Going general later is mostly **additive** (see §7), because the core pipeline is
domain-agnostic; only the catalog and data sources change per domain.

---

## 3. Correcting a common misconception

The "Google Lens breaks an object into complex 3D shapes and matches shapes" idea
is **not how modern visual product search works**. The actual technique is:

> **image embeddings + vector similarity search** — a vision encoder (CLIP /
> SigLIP) turns the photo into a high-dimensional vector, and an
> approximate-nearest-neighbor (ANN) search finds the closest vectors in a
> pre-indexed catalog.

3D shape decomposition / photogrammetry is a *different and much harder* problem
(mesh reconstruction) and is **not needed** for this project. The embedding +
vector-DB approach is both the correct technique and a strong resume signal
(computer vision + retrieval systems).

---

## 4. Architecture

```
                 ┌─────────────────────────────────────────────┐
   Camera /      │                 Mobile / PWA                 │
   barcode  ───▶ │        (React Native or web camera)          │
                 └───────────────────────┬─────────────────────┘
                                         │  image / barcode
                                         ▼
                 ┌─────────────────────────────────────────────┐
                 │              FastAPI backend                 │
                 │                                              │
                 │  ┌────────────── Identify ───────────────┐   │
                 │  │ 1. Barcode (ML Kit/ZXing) ─▶ exact ID  │   │
                 │  │ 2. else: SAM/YOLO crop ─▶ SigLIP embed │   │
                 │  │           ─▶ Qdrant/pgvector ANN match │   │
                 │  └────────────────────────────────────────┘   │
                 │                                              │
                 │  ┌───────────── Aggregate ───────────────┐   │
                 │  │  CatalogProvider  (Open Food Facts…)   │   │
                 │  │  ReviewSource[]   (Reddit, YouTube…)   │   │
                 │  │  HealthSource[]   (openFDA, OFF…)      │   │
                 │  │  PriceProvider[]  (eBay, SerpAPI…)     │   │
                 │  │  ImageSource[]    ("in-use" photos)    │   │
                 │  └────────────────────────────────────────┘   │
                 │                                              │
                 │  ┌───────────── Synthesize ──────────────┐   │
                 │  │  LLMProvider: normalize ratings,       │   │
                 │  │  pros/cons, health flags, scam signal, │   │
                 │  │  final structured summary              │   │
                 │  └────────────────────────────────────────┘   │
                 │                                              │
                 │              Cache layer (Redis/SQLite)      │
                 └───────────────────────┬─────────────────────┘
                                         │  structured summary
                                         ▼
                 ┌─────────────────────────────────────────────┐
                 │            Decision / summary page           │
                 └─────────────────────────────────────────────┘
```

### Provider interfaces (the key abstraction)

Everything external is a plugin so free ↔ paid is a swap:

- `CatalogProvider` — barcode/id → product record (name, brand, images, metadata).
- `ReviewSource` — product → list of reviews/comments + source rating.
- `HealthSource` — product → structured safety/health facts + flags.
- `PriceProvider` — product → list of offers (price, seller, url).
- `ImageSource` — product → "in-use" images.
- `LLMProvider` — messy aggregated text → structured summary JSON.

---

## 5. Tool selection (free vs. paid)

Verified current as of mid-2026; re-check before relying on limits.

| Subsystem | Free option | Paid upgrade | Worth paying? |
|---|---|---|---|
| Barcode scan | ML Kit / ZXing (on-device) | — | No — free is correct |
| Visual ID (embeddings) | CLIP/SigLIP + SAM/YOLO + Qdrant/pgvector (self-host) | Vertex Vision Warehouse, TinEye | Only for **coverage** of un-indexed products |
| Catalog + health data | Open Food Facts, openFDA (free, structured) | Barcode Lookup, UPCitemdb | No — excellent free for this domain |
| Reddit reviews | Reddit API free tier — **100 QPM, OAuth, needs approval, non-commercial only** | $0.24 / 1k calls (commercial) | No, for a portfolio project |
| YouTube reviews | YouTube Data API (10k units/day free) | higher quota | No |
| General web / Google ratings / Quora | Google Custom Search JSON (100/day free), **SerpAPI free = 250/mo** | SerpAPI Starter $25/mo (1k), Dev $75/mo (5k) | **Yes — #1 place paying helps** (structured SERP + ratings + Lens in one) |
| Price comparison (online) | eBay API (free tier), Amazon PA-API (needs affiliate sales) | SerpAPI Google Shopping, Keepa, Rainforest | **Yes — 2nd** (clean Shopping data) |
| Price comparison (local/in-store) | ~nothing reliable | — | Not solvable via API — stretch / fake-it-honestly |
| LLM synthesis | Gemini free, Groq free, local Llama (Ollama) | GPT / Claude (cheap at low volume) | Marginal — free tiers fine for demo |

**Bottom line:** build free-first. If you ever spend, spend on **SerpAPI**
(~$25/mo) since it single-handedly covers Google ratings + Shopping + Lens.

---

## 6. Suggested stack

- **Frontend:** React Native (native camera) or a mobile-friendly web PWA.
- **Backend:** FastAPI (Python) — great fit for the ML + API-orchestration work.
- **Vision:** ML Kit/ZXing (barcode) · SAM or YOLO (segment/crop) · SigLIP/CLIP
  (embeddings) · Qdrant or `pgvector` (ANN search).
- **Data:** Open Food Facts · openFDA · Reddit (PRAW) · YouTube Data API ·
  (optional) SerpAPI / eBay.
- **LLM:** pluggable — Gemini/Groq/Ollama free to start.
- **Infra:** caching (Redis or SQLite) to stay inside free rate limits.

**What this signals on a resume:** computer vision, vector/retrieval search,
multi-API data engineering, LLM orchestration, and clean pluggable architecture.

---

## 7. Phased roadmap

Each phase is independently demoable.

- **Phase 0 — Foundations**
  FastAPI skeleton, provider interfaces (§4), config, caching, tests.
- **Phase 1 — Identify (barcode path)**
  ML Kit/ZXing → Open Food Facts lookup → product record. Reliable and fast.
- **Phase 2 — Aggregate reviews**
  Reddit + YouTube + openFDA/OFF behind `ReviewSource`/`HealthSource`. Cache hard.
- **Phase 3 — Synthesize**
  `LLMProvider` turns aggregated text into a structured summary (ratings, pros/cons,
  health flags, scam signals). This is where the "one clean page" comes alive.
- **Phase 4 — Identify (visual path)**
  Seed a catalog from Open Food Facts images → SigLIP embeddings → Qdrant/pgvector.
  Add SAM/YOLO crop preprocessing. Fallback when no barcode.
- **Phase 5 — Prices & "in-use" images**
  `PriceProvider` (eBay/free first) + `ImageSource`. Online prices solid; "nearby"
  documented as a stretch goal.
- **Phase 6 — Capture UI**
  Mobile/PWA camera + the summary page.
- **Phase 7 (later) — Generalize beyond the first domain**
  Additive: add more `CatalogProvider`s, and a reverse-image API for the long tail.

---

## 8. Honest limitations / future work

- **Catalog coverage:** embedding search only matches products you've indexed.
  Matching *any* product in the world needs a large catalog or a paid
  reverse-image API. (Good "known limitations" section.)
- **Local/in-store prices:** not reliably available via API at any price.
- **Rate limits & ToS:** prefer official APIs; cache aggressively; keep Reddit
  usage non-commercial. Avoid brittle scraping where an API exists.
- **Paid cost at scale:** SerpAPI / Shopping APIs are not free at volume.
- **Visual ID accuracy** scales with catalog size and crop quality.

---

## 9. Open questions

- Which sub-domain first — food (richest health data) vs. cosmetics vs. supplements?
- Native app (React Native) vs. web PWA for the first demo?
- Which free LLM provider to standardize the synthesis prompt against?
