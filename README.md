# ShopLens

A demo online shop with real-time recommendations, an AI shopping assistant and image search.

**Status:** project setup only. No features or results yet.

- Design: [ARCHITECTURE.md](ARCHITECTURE.md)
- Plan: [tasks/plan.md](tasks/plan.md)

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
```

## Data

Put `articles.csv`, `customers.csv` and `transactions_train.csv` from the Kaggle H&M competition in `data/raw/`, then convert them to Parquet:

```powershell
.\.venv\Scripts\python.exe -m ml.prepare.load
```

Then check the data quality. This writes `reports/data_quality.md` and stops with an error if the data is bad:

```powershell
.\.venv\Scripts\python.exe -m ml.prepare.checks
```

To explore the data, open the notebook. The measured results are in [reports/findings.md](reports/findings.md).

```powershell
.\.venv\Scripts\python.exe -m jupyterlab notebooks/01_explore.ipynb
```

Split the purchases by date into train, validation (7 days) and test (the last 7 days). This writes three files to `data/processed/split/`:

```powershell
.\.venv\Scripts\python.exe -m ml.prepare.split
```

Score the best-sellers baseline. This writes the measured scores to [reports/results.md](reports/results.md):

```powershell
.\.venv\Scripts\python.exe -m ml.evaluate.baseline
```

## API

The API needs the database. Docker Desktop must be open. Copy `.env.example` to `.env` and put your own password in it.

```powershell
docker compose up -d --wait db
.\.venv\Scripts\python.exe -m backend.api.load_products
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --port 8000
```

Then open <http://127.0.0.1:8000/docs>. `GET /trending` returns the best sellers of the last 7 days in the data, and `GET /products/{article_id}` returns one product (404 if it does not exist). The API tests need the database running:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/api
```
