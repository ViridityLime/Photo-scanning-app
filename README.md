# Photo-scanning-app

Point your phone at a product, and get back a single **decision page**: what people
actually say about it (reviews from many sources), whether it's trustworthy /
healthy / a scam, images of it "in use," and whether you can get it cheaper
somewhere else.

This repo currently contains the **project design + roadmap**. See
[`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) for the full architecture, the
free-first tool choices, and the phased build plan.

## The idea in one paragraph

Take a picture (or scan the barcode) of a product in a store. The app identifies
the exact product, then pulls together opinions and facts from across the web —
review scores from multiple sites, real user comments, professional/health
verdicts, scam signals, "in-use" photos, and price comparisons — and uses an LLM
to synthesize it all into one clean summary you can trust before you buy.

## Status

- [x] Idea + requirements captured
- [x] Architecture + tool selection ([`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md))
- [ ] Backend scaffold (FastAPI + provider interfaces)
- [ ] Barcode + Open Food Facts identification path
- [ ] Visual (embedding) identification path
- [ ] Review aggregation providers
- [ ] LLM synthesis layer
- [ ] Mobile / PWA capture UI

## First target domain

Packaged consumer goods (food, drinks, supplements, cosmetics). This is a
deliberate choice — see the spec for why it makes the two hardest problems
(building a product catalog and sourcing trustworthy data) dramatically easier by
leaning on free, structured datasets like Open Food Facts and openFDA.
