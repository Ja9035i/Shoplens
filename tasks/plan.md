# Implementation Plan: ShopLens

## Overview
A demo online shop with real-time recommendations, an AI shopping and support assistant,
image search, A/B testing, monitoring and automatic retraining. The full design is in
[ARCHITECTURE.md](../ARCHITECTURE.md). The task checklist is in [todo.md](todo.md).

The user's main goal is learning, so every task ends with a lesson.

## How each task runs
1. **Explain:** what will be built and why.
2. **Build:** Claude writes the code and runs it.
3. **Verify:** run the checks listed in the task. Show real output.
4. **Teach:** every tool and skill used, tool by tool, from basics, with a tiny example and interview questions.
5. **Your turn:** the user makes one small change or answers a question.
6. **Do not commit or push** (see `CLAUDE.md`). List the changed files, then wait for the user before the next task.

## Machine (checked 2026-12-13)
| Item | Found | Effect |
|---|---|---|
| Python | 3.12.10 | Use a virtual environment |
| RAM | about 23 GB | Enough for the last 3 months of data |
| GPU | NVIDIA RTX 5050 Laptop | Train locally; Colab only if it fails |
| Node | 25.2.1 | Check it works with the chosen Next.js version; else use an LTS release |
| Docker | 28.5.1 | Move its disk image to D: before pulling images |
| Free space | C: 23.7 GB, D: 78 GB | Keep project, data and Docker on D: |

## Architecture decisions
- **Website early, then improve the model behind it.** ARCHITECTURE.md lists the website as step 8.
  This plan builds a small working shop at Task 8 and keeps improving it, so there is always something to see.
- **Three time periods:** train, validation week (for choosing settings), test week (for reported scores only).
- **Live updates in two steps:** first write clicks straight to Redis, then put Kafka in between.
  Each half can be understood and tested alone.
- **One event interface** so Kafka (local) can be swapped for Redis Streams (online).
- **Recommender inside the FastAPI app.** No separate model service.
- **No real login.** A sample-user switcher sets a signed session cookie. Staff pages need a password
  from an environment variable, because the link will be public.
- **Secrets** only in `.env`, never committed.

## Dependency graph
```
H&M CSVs → Parquet → quality checks → time split → metrics
                                                     │
                              best sellers → API + PostgreSQL → shop home page
                                                     │
                   bought-together → two-tower + FAISS → ranker → /recommendations
                                                     │
                              events → Redis → Kafka → browse, cart, orders
                                                     │
                                       CI, Compose, deploy   (stage 1 done)
                                                     │
                  chat + search → order tools → refunds → safety → tests
                                                     │
                  image search · A/B testing · monitoring · retraining
```

---

## Phase 0: Setup

### Task 1: Project skeleton
Create the virtual environment, folders and a first test. No Git commands (see `CLAUDE.md`).
- Acceptance: `.gitignore` covers `data/`, `.env`, `.venv/`, models; one test passes.
- Verify: `pytest`; `.gitignore` lists `data/`.
- Depends on: none. Files: `.gitignore`, `requirements.txt`, `pyproject.toml`, `tests/test_setup.py`, `README.md`. Size: S
- Learn: project structure, virtual environments, `.gitignore`, pytest.

## Phase 1: Data

### Task 2: Load the data
Convert the three CSVs to Parquet with DuckDB, keeping `article_id` as text (leading zeros).
- Acceptance: row counts of CSV and Parquet match; one command runs it.
- Verify: `python -m ml.prepare.load`; `pytest tests/test_load.py`.
- Depends on: 1, and the user's Kaggle download. Files: `ml/prepare/load.py`, `tests/test_load.py`. Size: S
- Learn: DuckDB, CSV against Parquet, data types.

### Task 3: Data quality checks
- Acceptance: report covers missing values, duplicates, unknown IDs, date range; bad data stops the run.
- Verify: `python -m ml.prepare.checks`; a test with a broken sample fails as expected.
- Depends on: 2. Files: `ml/prepare/checks.py`, `tests/test_checks.py`, `reports/data_quality.md`. Size: S
- Learn: data quality, assertions.

### Task 4: Explore the data
- Acceptance: five written findings, each with a query and a chart.
- Verify: notebook runs top to bottom.
- Depends on: 3. Files: `notebooks/01_explore.ipynb`, `reports/findings.md`. Size: M
- Learn: GROUP BY, window functions, pandas, charts.

### Checkpoint A
- [ ] Tests pass; data loads from a fresh run
- [ ] User can explain the five findings

## Phase 2: A working shop with a simple recommender

### Task 5: Time split and metrics
- Acceptance: train, validation and test periods do not overlap; Recall@K and MAP@12 match hand-worked examples.
- Verify: `pytest tests/test_metrics.py tests/test_split.py`.
- Depends on: 3. Files: `ml/prepare/split.py`, `ml/evaluate/metrics.py`, two test files. Size: S
- Learn: why time splits matter, data leakage, MAP@12 by hand.

### Task 6: Best-sellers baseline
- Acceptance: validation and test MAP@12 recorded; result is reproducible.
- Verify: `python -m ml.evaluate.baseline` gives the same numbers twice.
- Depends on: 5. Files: `ml/retrieval/popular.py`, `ml/evaluate/baseline.py`, `reports/results.md`. Size: S
- Learn: baselines.

### Task 7: API with trending products
PostgreSQL in Docker, products loaded, `GET /trending` and `GET /products/{id}`.
- Acceptance: endpoints return real products; unknown ID returns 404.
- Verify: `docker compose up -d db`; `pytest tests/api`.
- Depends on: 6. Files: `docker-compose.yml`, `backend/api/main.py`, `backend/api/db.py`, `backend/api/load_products.py`, `tests/api/test_products.py`. Size: M
- Learn: FastAPI, REST, PostgreSQL, Docker basics.

### Task 8: Shop home page
- Acceptance: trending products show in a grid with loading, empty and error states; works on phone width.
- Verify: `npm run build`; open the page in a browser.
- Depends on: 7. Files: `web/app/page.tsx`, `web/components/ProductCard.tsx`, `ProductRow.tsx`, `Header.tsx`, `web/lib/api.ts`. Size: M
- Learn: how the website talks to the API, CORS.

### Checkpoint B
- [ ] A browser shows real products from the database
- [ ] Baseline score written down

## Phase 3: Better recommendations

### Task 9: Bought-together model
- Acceptance: returns related items; recall and MAP@12 compared with the baseline.
- Verify: `pytest tests/test_covisit.py`; results added to `reports/results.md`.
- Depends on: 6. Files: `ml/retrieval/covisit.py`, its test, `reports/results.md`. Size: S
- Learn: collaborative filtering.

### Task 10: Product page
`/products/{id}/similar` (same type and colour) and `/bought-together`, shown on `/product/[id]`.
- Acceptance: both rows appear; clicking a card opens that product.
- Verify: `pytest tests/api`; `npm run build`; click through.
- Depends on: 8, 9. Files: `backend/api/related.py`, `web/app/product/[id]/page.tsx`, a test. Size: M
- Learn: joining model output with product data.

### Task 11: Two-tower model
- Acceptance: trains on the GPU; the user side uses recent items; run is logged in MLflow.
- Verify: `python -m ml.retrieval.train`; loss falls; run visible in `mlflow ui`.
- Depends on: 5. Files: `ml/retrieval/dataset.py`, `model.py`, `train.py`, a shape test. Size: M
- Learn: PyTorch, embeddings, loss, negative sampling, MLflow.

### Task 12: FAISS search and candidate recall
- Acceptance: Recall@200 reported for two-tower, bought-together, popular and all combined.
- Verify: `pytest tests/test_index.py`; table in `reports/results.md`.
- Depends on: 9, 11. Files: `ml/retrieval/index.py`, `ml/evaluate/candidates.py`, a test. Size: S
- Learn: FAISS, exact against approximate search.

### Task 13: Ranking features
- Acceptance: one row per user and candidate with a label; features use only earlier data.
- Verify: `pytest tests/test_features.py`, including a leakage test.
- Depends on: 12. Files: `ml/ranking/features.py`, its test. Size: S
- Learn: feature engineering, leakage.

### Task 14: LightGBM ranker
- Acceptance: tuned on validation only; test MAP@12 reported next to every earlier model; feature importance listed.
- Verify: `python -m ml.ranking.train`; `reports/results.md` updated.
- Depends on: 13. Files: `ml/ranking/train.py`, `ml/ranking/predict.py`, a test. Size: S
- Learn: gradient boosting, learning to rank, overfitting.
- If it does not beat Task 9, record that and find out why before moving on.

### Task 15: Personal recommendations on the website
- Acceptance: `GET /recommendations` returns 12 items with a reason; user switcher changes them; new visitor gets trending.
- Verify: `pytest tests/api`; 95% of 200 local requests finish under 200 ms.
- Depends on: 10, 14. Files: `backend/recommender/pipeline.py`, `rules.py`, `backend/api/recommendations.py`, `web/components/UserSwitcher.tsx`, a test. Size: M
- Learn: serving models, cold start, latency.

### Checkpoint C
- [ ] Different sample users see different products
- [ ] Results table compares all models honestly

## Phase 4: Live, complete and online

### Task 16: Clicks change recommendations
- Acceptance: `POST /events` stores the last 20 items in Redis; next recommendations reflect them.
- Verify: `pytest tests/api/test_events.py`; click a product, refresh home.
- Depends on: 15. Files: `backend/api/events.py`, `backend/recommender/history.py`, `web/lib/events.ts`, a test. Size: M
- Learn: Redis.

### Task 17: Kafka between click and Redis
- Acceptance: a worker updates Redis from Kafka; a repeated message has no extra effect; stopping the worker loses no clicks.
- Verify: integration test; stop the worker, click, restart, check history.
- Depends on: 16. Files: `backend/events/bus.py`, `backend/worker/consume.py`, `docker-compose.yml`, a test. Size: M
- Learn: Kafka, offsets, idempotency.

### Task 18: Browse and search page
- Acceptance: search, category and colour filters, pagination.
- Verify: `pytest tests/api`; `npm run build`.
- Depends on: 8. Files: `backend/api/products.py`, `web/app/browse/page.tsx`, `FilterPanel.tsx`, a test. Size: M
- Learn: query parameters, pagination, SQL indexes.

### Task 19: Cart and demo order
- Acceptance: add to cart records an event; placing an order saves it for that user; no payment.
- Verify: `pytest tests/api/test_orders.py`.
- Depends on: 16. Files: `backend/api/orders.py`, `backend/api/session.py`, `web/app/cart/page.tsx`, a test. Size: M
- Learn: transactions, sessions.

### Task 20: Behind-the-scenes and results pages
- Acceptance: `/insights` shows recent clicks, source of each item and time per stage; `/results` charts real scores.
- Verify: numbers match `reports/results.md`.
- Depends on: 15. Files: `backend/api/metrics.py`, two web pages, `LatencyBar.tsx`, `MetricChart.tsx`. Size: M
- Learn: showing model results, measuring time per stage.

### Task 21: Run everything, test everything
- Acceptance: `docker compose up` starts the whole system; CI workflow file written; load test recorded.
- Verify: run from a clean copy of the folder; load test report. The user pushes to GitHub to see CI run.
- Depends on: 17-20. Files: `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `scripts/load_test.py`. Size: M
- Learn: Docker Compose, CI, load testing.

### Task 22: Deploy stage 1
- Acceptance: public link works with a small data sample; README explains results and limits.
- Verify: open the link on a phone.
- Depends on: 21. Files: `backend/events/redis_streams.py`, deploy config, `README.md`. Size: M
- Before this: read the Kaggle rules on showing data and images publicly. Confirm with the user before publishing anything.
- Learn: deployment, environment variables.

### Checkpoint D: resume ready
- [ ] Public link and README with measured numbers
- [ ] User can explain the whole flow without notes

## Phase 5: AI assistant

### Task 23: Chat that finds products
- Acceptance: "beach trip under X" returns real products within budget; chat panel shows cards.
- Verify: `pytest tests/agent` with a fake model; try 10 real messages.
- Depends on: 22. Files: `backend/agent/graph.py`, `tools.py`, `search.py`, `web/components/ChatPanel.tsx`, a test. Size: M
- Learn: LLMs, tool calling, LangGraph, pgvector.

### Task 24: Order tracking
- Acceptance: shows only the current user's orders; user ID comes from the session.
- Verify: test that asking for another user's order fails.
- Depends on: 19, 23. Files: `backend/agent/tools.py`, `web/app/orders/page.tsx`, a test. Size: M
- Learn: authorisation.

### Task 25: Policy answers
- Acceptance: answers quote our policy documents; says it does not know when the documents do not cover it.
- Verify: 15 policy questions checked.
- Depends on: 23. Files: `policies/*.md`, `backend/agent/rag.py`, a test. Size: M
- Learn: RAG.

### Task 26: Cancel with confirmation
- Acceptance: nothing changes until the customer confirms; shipped orders cannot be cancelled.
- Verify: tests for both.
- Depends on: 24. Files: `backend/agent/tools.py`, `graph.py`, `ChatPanel.tsx`, a test. Size: M
- Learn: safe actions.

### Task 27: Refunds with staff approval
- Acceptance: refund waits for approval; cannot exceed the amount paid; staff page needs a password.
- Verify: tests for amount limit and unauthorised approval.
- Depends on: 25, 26. Files: `backend/api/admin.py`, `backend/agent/tools.py`, `web/app/admin/approvals/page.tsx`, a test. Size: M
- Learn: human in the loop.

### Task 28: Safety and limits
- Acceptance: attack messages cannot bypass tool rules; rate limit on `/chat`; every tool call logged.
- Verify: attack test set passes.
- Depends on: 27. Files: `backend/agent/guard.py`, `backend/api/chat.py`, a test. Size: S
- Learn: prompt injection.

### Task 29: Assistant test set and results page
- Acceptance: about 100 cases; pass rate, cost and response time reported.
- Verify: `python -m eval.run`.
- Depends on: 28. Files: `eval/cases.yaml`, `eval/run.py`, `web/app/admin/agent/page.tsx`. Size: M
- Learn: evaluating AI systems.

### Task 30: Deploy the assistant
- Acceptance: works on the public link; no key visible in the browser.
- Verify: chat on the public link; inspect network requests.
- Depends on: 29. Files: deploy config, `README.md`. Size: S

### Checkpoint E
- [ ] Assistant pass rate recorded; failures listed honestly

## Phase 6: Extras and production

### Task 31: Image search
- Acceptance: upload returns similar products; only JPG/PNG up to 5 MB; uploads not stored.
- Verify: API tests; try 10 photos.
- Depends on: 22. Files: `ml/retrieval/images.py`, `backend/api/image_search.py`, `web/app/search/image/page.tsx`, a test. Size: M
- Learn: CLIP, computer vision basics.

### Task 32: A/B assignment and logging
- Acceptance: a user always gets the same group; what was shown, clicked and bought is recorded.
- Verify: `pytest tests/test_assign.py`.
- Depends on: 22. Files: `backend/experiments/assign.py`, `log.py`, a test. Size: S
- Learn: experiment design, hashing.

### Task 33: Experiment results with simulated visitors
- Acceptance: simulator, z-test, group-size check and dashboard; page says visitors are simulated.
- Verify: tests with a known effect and with no effect.
- Depends on: 32. Files: `scripts/simulate.py`, `backend/experiments/stats.py`, `web/app/admin/experiments/page.tsx`, a test. Size: M
- Learn: p-value, sample size.

### Task 34: Monitoring
- Acceptance: dashboard shows response time and errors; one test alert fires.
- Verify: trigger the alert on purpose.
- Depends on: 21. Files: `backend/api/monitoring.py`, `ops/prometheus.yml`, `ops/grafana/*`, `docker-compose.yml`. Size: M
- Learn: Prometheus, Grafana.

### Task 35: Automatic retraining
- Acceptance: scheduled pipeline replaces the model only if validation score improves; can roll back.
- Verify: feed a deliberately bad model and see it rejected.
- Depends on: 14, 34. Files: `ops/airflow/dags/retrain.py`, `ml/evaluate/gate.py`, `docker-compose.yml`, a test. Size: M
- Learn: Airflow.

### Task 36: Final write-up
- Acceptance: README, architecture up to date, demo video, resume bullets using only measured numbers.
- Verify: every number traces to a report.
- Depends on: 30, 31, 33, 35. Files: `README.md`, `ARCHITECTURE.md`, `reports/resume_bullets.md`. Size: M

### Checkpoint F: complete
- [ ] Everything runs from a fresh clone
- [ ] User can answer interview questions on every part

---

## Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| C: drive fills up (Docker images) | High | Move Docker's disk image to D: before Task 7 |
| Ranker or two-tower does not beat simple methods | Medium | Report it, keep the best method, explain why |
| Free hosting limits or changes | Medium | Check limits at Task 22; use a small sample online |
| H&M rules forbid public images or data | High | Read at Task 2; use placeholders or a made-up catalogue online |
| Scope is large (36 tasks) | High | Checkpoint D is a complete, resume-ready project on its own |
| User falls behind on understanding | High | No next task until the "your turn" step is done |

## Open questions
- Project name: keep "ShopLens" or choose another? (needed before Task 22)
- GitHub repo public or private until stage 1 is done?
