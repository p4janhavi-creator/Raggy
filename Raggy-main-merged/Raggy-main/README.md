# Raggy AI Architect: backend

Recommends a RAG stack from a curated dataset of real precedents. The matcher and compatibility
rules decide what is recommended; the LLM only explains it, and a grounding check rejects any
explanation that names something outside the retrieved precedents.

Current data snapshot: 86 catalog components and 49 precedent records (6 original + 43 imported
from `data/precedents_to_verify.csv`). The imported rows retain their supplied evidence labels;
`checked=yes` records the supplied audit status and is not a claim that every metric is independently
reproduced. Component attributes intentionally remain blank when the source did not establish them.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-local.txt     # runtime + sentence-transformers (requirements-dev.txt = tests only)
cp .env.example .env                      # set DATABASE_URL
docker compose up -d db                   # optional: local Postgres with pgvector
python -m scripts.prestart                # extension, tables, seed data, embeddings (idempotent)
uvicorn app.main:app --reload             # http://localhost:8000/docs
pytest
```

## How a request flows
```
POST /recommend
  rate limit (per client)
  -> recommender.recommend   hard filters -> compatibility rules -> profile score
                             + use_case similarity (query embedded, compared with stored vectors)
  -> recommender.attach_explanation
        cache hit?   -> return it
        LLM budget?  -> else template
        LLM call -> grounding check -> retry with the problems listed -> else template
```
Layering: routes -> services -> repositories / providers. Nothing calls upward.

## Endpoints
- `GET  /health`            liveness, no DB call (safe for keep-alive pings, never rate limited)
- `GET  /components`        catalog, optional `?category=`
- `GET  /precedents`        all stored precedents; `GET /precedents/{id}` one
- `POST /recommend`         `data_type, scale, latency_need, budget_tier, hosting` plus optional
  `use_case` (free text, max 1000 chars), `limit` (1-10), `explain` (default true)

Response: ranked `matches` (score, stack, evidence level, source link, rule warnings), `excluded`
with reasons, `explanation` (`text` with `[n]` citations, `citations`, `source` = `llm` or
`template`, `cached`), `similarity_used`, and `notices` listing any degradation (embeddings down,
precedents not embedded yet).

Every error is `{"error": code, "message": text, "request_id": ...}`:
`validation_error` 422, `not_found` 404, `rate_limited` 429 (with `Retry-After`),
`database_unavailable` 503, `internal_error` 500. LLM or embedding trouble is never an error
response: matches are still returned and `explanation.note` / `notices` say what degraded.

## Design decisions worth knowing
- **Embeddings**: precedent vectors are precomputed (`scripts.embed_precedents`); only the user's
  `use_case` is embedded at request time, and that vector is cached. Raw bge cosine scores sit around
  0.5-1.0, so they are rescaled with `SIMILARITY_FLOOR` before blending (30% of the base score).
  Similarity can reorder matches but never overrides hard filters or compatibility blockers.
- **Grounding check** (`services/explainer.py`): rejects explanations that name a catalog component
  outside the retrieved stacks, cite a precedent that was not provided, contain URLs other than the
  sources, or state percentages not present in the prompt. Quoting a precedent's title verbatim is
  allowed. Strict by design: the retry tells the model what to fix, then a deterministic template
  is used.
- **Caching** (`cache_entries` table): explanations are keyed by a hash of the full prompt, which
  contains all the data, so changing the dataset, the model or the question changes the key. Template
  fallbacks are never cached, so the LLM gets another chance next time. Cache failures are swallowed.
- **Rate limiting** is in process memory, so run one uvicorn worker (the start script does). Set
  `TRUSTED_PROXY_HOPS=1` behind Render/HF so the real client IP is used.

## Precedent data updates

The production seed is `data/precedents.seed.json`. The source CSV and its audit are retained in
`data/precedents_to_verify.csv`, `data/sourcing_audit.json`, and `data/sourcing_audit.txt`.
To import additional `checked=yes` rows without duplicating existing titles or URLs:

```bash
python -m scripts.import_precedents_csv --write
```

The importer validates each record against the Pydantic precedent schema and current component
catalog. It does not independently verify the underlying external sources.

## Tests
`pytest` runs everything that needs no database. Set `TEST_DATABASE_URL` to a Postgres with pgvector
for the DB and API tests (each test rolls back). No test needs a model, an API key or the network.

Deploying: see `DEPLOY.md`.
