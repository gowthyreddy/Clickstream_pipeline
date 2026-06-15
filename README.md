# OTTO Clickstream Pipeline

End-to-end data pipeline that processes the [OTTO e-commerce dataset](https://www.kaggle.com/competitions/otto-recommender-system) from raw clickstream JSONL into an analytics-ready star schema in BigQuery.

## Architecture

```
data/train.jsonl
      │
      ▼  ingest_otto_to_mongo.py
MongoDB Atlas  (otto.sessions)
      │
      ▼  extract_to_bq.py
BigQuery  (otto_raw.events_raw)
      │
      ▼  dbt
BigQuery  (staging views + mart tables)
```

## Stack

- **MongoDB Atlas** — session store and enrichment layer
- **Google BigQuery** — data warehouse
- **dbt (BigQuery adapter)** — transformation and modeling

## Repository Structure

```
├── ingest_otto_to_mongo.py   # Load OTTO JSONL → MongoDB (with enrichment)
├── extract_to_bq.py          # Flatten MongoDB sessions → BigQuery raw table
├── test-bigquery             # Verify BigQuery connectivity
├── requirements.txt
└── otto_dbt/                 # dbt project
    └── models/
        ├── staging/          # Typed, cleaned source views
        └── marts/            # Star schema fact and dimension tables
```

## Setup

**Prerequisites:** Python 3.9+, MongoDB Atlas cluster, GCP project with BigQuery enabled, service account with BigQuery Admin role.

```bash
pip install -r requirements.txt
```

Create `.env` at the project root:

```env
MONGO_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/
GCP_PROJECT_ID=your-gcp-project-id
BQ_DATASET_RAW=otto_raw
GCP_CREDENTIALS_PATH=/path/to/gcp_credentials.json
```

Configure dbt at `~/.dbt/profiles.yml`:

```yaml
otto_dbt:
  target: dev
  outputs:
    dev:
      type: bigquery
      method: service-account
      project: your-gcp-project-id
      dataset: otto_raw
      keyfile: /path/to/gcp_credentials.json
      threads: 4
      timeout_seconds: 300
```

## Running the Pipeline

**1. Download the dataset**

Get `train.jsonl` from the [Kaggle competition](https://www.kaggle.com/competitions/otto-recommender-system/data) and place it at `data/train.jsonl`.

**2. Ingest into MongoDB**

```bash
python ingest_otto_to_mongo.py
```

Samples 2% of sessions, enriches each with event counts and session duration, then bulk-inserts into MongoDB.

**3. Extract to BigQuery**

```bash
python extract_to_bq.py
```

Flattens sessions into one row per event and full-refresh loads into `otto_raw.events_raw`.

**4. Run dbt**

```bash
cd otto_dbt
dbt deps
dbt run
dbt test
```

## Data Model

The dbt project produces a star schema split across two schemas in BigQuery:

| Table | Schema | Grain |
|-------|--------|-------|
| `fct_events` | marts | One row per event |
| `fct_sessions` | marts | One row per session |
| `dim_date` | marts | One row per calendar day (2022) |
| `dim_items` | marts | One row per item |
| `dim_event_type` | marts | Click / cart / order reference |

Staging models (`stg_events`, `stg_sessions`, `stg_items`) are materialized as views; mart models are materialized as tables.

## Dataset

Built on the OTTO e-commerce clickstream dataset from Kaggle's [Multi-Objective Recommender System](https://www.kaggle.com/competitions/otto-recommender-system) competition. The raw data file is not included in this repo — download it separately from Kaggle and place it at `data/train.jsonl`.
