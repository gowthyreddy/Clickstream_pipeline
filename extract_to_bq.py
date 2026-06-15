import os
import json
import tempfile
from pymongo import MongoClient
from google.cloud import bigquery
from google.oauth2 import service_account
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()

# ─── CONFIG ───────────────────────────────────────────────────────────────────
MONGO_URI       = os.getenv("MONGO_URI")
GCP_PROJECT     = os.getenv("GCP_PROJECT_ID")
CREDENTIALS     = os.getenv("GCP_CREDENTIALS_PATH")
BQ_DATASET      = os.getenv("BQ_DATASET", "otto_raw")
BQ_TABLE        = "events_raw"
BATCH_SIZE      = 1000   # rows per BigQuery insert
# ──────────────────────────────────────────────────────────────────────────────


def extract_from_mongo():
    """
    Pull sessions from MongoDB and flatten into one row per event.
    Nested structure (one doc per session) → flat rows (one row per event).
    """
    print("Connecting to MongoDB...")
    client      = MongoClient(MONGO_URI)
    collection  = client["otto"]["sessions"]
    total_docs  = collection.count_documents({})
    print(f"Found {total_docs:,} sessions in MongoDB")

    rows = []
    for session in tqdm(collection.find({}), total=total_docs, desc="Extracting"):
        session_id = session["session"]
        for event in session.get("events", []):
            rows.append({
                "session_id":    session_id,
                "aid":           event["aid"],
                "ts":            event["ts"],
                "event_type":    event["type"],
                "total_events":  session.get("total_events", 0),
                "converted":     session.get("converted", False),
                "_ingested_at":  str(session.get("_ingested_at", "")),
            })

    client.close()
    print(f"Extracted {len(rows):,} events total")
    return rows


def load_to_bigquery(rows):
    print("Connecting to BigQuery...")
    credentials = service_account.Credentials.from_service_account_file(CREDENTIALS)
    client      = bigquery.Client(project=GCP_PROJECT, credentials=credentials)

    # Create dataset if it doesn't exist
    dataset_ref = bigquery.Dataset(f"{GCP_PROJECT}.{BQ_DATASET}")
    client.create_dataset(dataset_ref, exists_ok=True)

    schema = [
        bigquery.SchemaField("session_id",   "INTEGER"),
        bigquery.SchemaField("aid",          "INTEGER"),
        bigquery.SchemaField("ts",           "INTEGER"),
        bigquery.SchemaField("event_type",   "STRING"),
        bigquery.SchemaField("total_events", "INTEGER"),
        bigquery.SchemaField("converted",    "BOOLEAN"),
        bigquery.SchemaField("_ingested_at", "STRING"),
    ]

    table_ref  = f"{GCP_PROJECT}.{BQ_DATASET}.{BQ_TABLE}"
    job_config = bigquery.LoadJobConfig(
        schema            = schema,
        write_disposition = bigquery.WriteDisposition.WRITE_TRUNCATE,
        source_format     = bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
    )

    # Write all rows to a single temp file
    print(f"Writing {len(rows):,} rows to temp file...")
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
        temp_path = f.name

    # Single file upload — one API call instead of thousands
    print("Uploading to BigQuery...")
    with open(temp_path, "rb") as f:
        job = client.load_table_from_file(f, table_ref, job_config=job_config)
        job.result()  # wait for completion

    table = client.get_table(table_ref)
    print(f"\n✅ Done. {table.num_rows:,} rows in {table_ref}")

def main():
    rows = extract_from_mongo()
    load_to_bigquery(rows)


if __name__ == "__main__":
    main()

