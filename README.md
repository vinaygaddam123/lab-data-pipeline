# Lab Data Pipeline -- REST API to PostgreSQL

A data pipeline for plant transformation experiments. It pulls nested JSON from an electronic lab notebook **REST API** (a Benchling-style mock), models it into a **relational PostgreSQL database**, loads it **incrementally and idempotently**, and shows results in a **Streamlit dashboard**. All data is synthetic.

## Architecture
```
Mock lab notebook API (FastAPI)  -->  extract.py  -->  transform.py  -->  load.py  -->  PostgreSQL  -->  Streamlit dashboard
 paginated, token auth,             pagination,      nested JSON ->     upserts,       experiments
 modified_since filter              retries,         3 tables +         one            samples
                                    incremental      quality report     transaction    measurements
```

## Data model
| Table | Key | Content |
| --- | --- | --- |
| `experiments` | experiment_id | species, construct, method, operator, created / modified dates |
| `samples` | sample_id → experiment_id | explant type, status (checked against the allowed values) |
| `measurements` | sample_id + type + date | value and unit (e.g. GFP fluorescence) |
| `load_state` | source | last modified date loaded, for incremental runs |

## What makes it robust
- **Pagination** with `nextToken`, and **bearer-token** authentication.
- **Retries with exponential backoff** on 429 and 5xx errors; a 401 fails immediately.
- **Incremental loads:** each run asks only for records modified since the last load.
- **Idempotent upserts** (`on conflict do update`) inside one transaction: rerunning never duplicates rows, and a failed run changes nothing.
- **Data-quality report:** duplicate measurements dropped, missing values counted.

## Result (synthetic data, local PostgreSQL 16)
| Run | Experiments | Samples | Measurements | Missing values |
| --- | --- | --- | --- | --- |
| First (full) | 60 | 279 | 850 | 13 |
| Second (incremental) | 0 | 0 | 0 | 0 |

### Screenshots (run on Windows, 12 Dec 2026)

**Two pipeline runs:** the first loads everything, the second loads nothing new (incremental load works).

![Pipeline runs](images/run_results.png)

**Tests:** 4 passed (the warning comes from the FastAPI test library, not from this code).

![Tests](images/tests.png)

**Dashboard:** success rate by species and construct, and average GFP per week. The data is synthetic, so these numbers have no biological meaning.

![Dashboard table](images/dashboard_table.png)

![Dashboard chart](images/dashboard_chart.png)

## Run
Needs Python 3.10+ and Docker Desktop.
```bash
docker compose up -d                       # PostgreSQL 16 on port 5432 (user/password postgres)
python -m venv .venv                       # then activate: Windows .venv\Scripts\activate, Mac/Linux source .venv/bin/activate
pip install -r requirements.txt
uvicorn mock_api.app:app --port 8000       # terminal 1, keep it running
python -m pipeline.run                     # terminal 2; run twice to see the incremental load
streamlit run dashboard/app.py             # success rate by construct, GFP per week
python -m pytest -q tests                  # 4 tests: pagination, incremental, auth, flattening
```
Defaults match `docker-compose.yml`. To use another database or API, set `DATABASE_URL`, `LAB_API_URL` or `LAB_API_TOKEN`.

## Next steps
- Point `extract.py` at the real Benchling API (same pattern: paginated list endpoints with `nextToken` and `modifiedAt` filters).
- Schedule it with cron or Airflow, and alert on quality issues.
- Add data-entry validation upstream, so errors are caught when scientists type them, not later.
