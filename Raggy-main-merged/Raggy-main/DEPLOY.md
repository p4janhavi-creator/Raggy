# Deploying

Target: **Supabase** (Postgres + pgvector) plus **Render** or a **Hugging Face Space** (Docker) for
the API. Free-tier limits change, so check each provider's current limits before you commit.

## 0. Before you deploy
- `data/precedents.seed.json` contains 49 records: 6 original records plus 43 rows imported
  from `data/precedents_to_verify.csv`. The imported records preserve their supplied evidence
  classifications. `checked=yes` reflects the supplied sourcing audit, not independent reproduction
  of reported metrics. Review source links and evidence before making external claims.
- To import future checked rows, update the CSV and run
  `python -m scripts.import_precedents_csv --write`. The importer skips duplicate titles and URLs.
- Get a Groq API key and a Hugging Face access token (read scope is enough).

## 1. Database (Supabase)
1. Create a project and copy the connection string from **Connect**. The session pooler string
   works on IPv4-only hosts like Render's free tier.
2. Nothing else to run by hand: the container's prestart step does `CREATE EXTENSION vector`,
   creates tables, loads the seed data and embeds new precedents on every start (all idempotent).
   If the extension statement is refused, enable `vector` under Database > Extensions and redeploy.
3. The engine already disables psycopg's prepared statements, which PgBouncer transaction pooling
   (port 6543) does not support.

## 2a. API on Render
1. New > Blueprint, pick the repo (it reads `render.yaml`).
2. Fill the secrets: `DATABASE_URL`, `GROQ_API_KEY`, `HF_API_TOKEN`, `CORS_ORIGINS`
   (JSON list with your frontend URL).
3. `LLM_MODEL` in `render.yaml` is a Groq model id. Confirm it in your Groq console; ids change.
4. Free web services sleep after inactivity. Ping `/health` every ~10 minutes (e.g. UptimeRobot) to
   keep it warm. `/health` makes no DB call and is never rate limited.

## 2b. API on a Hugging Face Space (alternative)
New Space > Docker. Add this header to the Space's `README.md`:
```
---
sdk: docker
app_port: 7860
---
```
Set the variable `PORT=7860`, `TRUSTED_PROXY_HOPS=1`, and the same secrets as above.

## 3. Check it
```
curl https://<your-api>/health
curl -X POST https://<your-api>/recommend -H 'content-type: application/json' \
  -d '{"data_type":"mixed","scale":"small","latency_need":"interactive","budget_tier":"free","hosting":"local","use_case":"search my own notes"}'
```
`similarity_used: true` means embeddings work; `explanation.source: "llm"` means Groq works. If
either is off, `notices` / `explanation.note` say why.

## Environment reference
See `.env.example`. Things that bite:
- Use `EMBEDDING_PROVIDER=hf_api` when deployed. `local` needs `requirements-local.txt` (PyTorch),
  which the Docker image does not install.
- Changing the embedding model: `EMBEDDING_DIM` must match it, and the
  `precedents.use_case_embedding` column was created with the old size, so recreate that column,
  then run `python -m scripts.embed_precedents --all`.
- `TRUSTED_PROXY_HOPS` must be 1 behind Render or HF, otherwise every visitor shares one
  rate-limit bucket.
- Rate limits and the LLM budget are per process. Keep a single worker.
- The free Groq tier has its own request limits. `LLM_MAX_CALLS_PER_MINUTE` makes the app fall back
  to the template before Groq starts refusing.
- `HF_API_URL` defaults to the Hugging Face router endpoint for feature extraction. It is
  configurable because that URL has changed before.

## CI
`.github/workflows/ci.yml` runs pytest against a `pgvector/pgvector:pg16` service on every push.
