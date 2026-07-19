# scanscout

Product scanner + review aggregator. Scan a barcode, get a single summary of
what the internet says about it.

See [PROJECT_PLAN.md](./PROJECT_PLAN.md) for scope, phases, and MVP constraints.

## Local setup (Phase 0)

```bash
# Infra (Postgres + Redis)
docker compose up -d

# Python env
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # if you don't already have a .env

# API (creates tables on startup; or run: alembic upgrade head)
uvicorn app.main:app --reload
```

- Health: [http://localhost:8000/health](http://localhost:8000/health)
- Product: [http://localhost:8000/product/{barcode}](http://localhost:8000/product/3017620422003)
- Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)

```bash
pytest
```
