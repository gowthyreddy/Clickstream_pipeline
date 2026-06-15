import json
import random
import os
from pathlib import Path

from pymongo import MongoClient, InsertOne
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()
# ─── CONFIG ───────────────────────────────────────────────────────────────────
MONGO_URI        = os.getenv("MONGO_URI")
DB_NAME          = "otto"
COLLECTION_NAME  = "sessions"
SAMPLE_RATE      = 0.02          # 10% of sessions
BATCH_SIZE       = 500           # documents per bulk insert
JSONL_PATH       = Path("data/train.jsonl")   # adjust to your file path
RANDOM_SEED      = 42
# ──────────────────────────────────────────────────────────────────────────────

random.seed(RANDOM_SEED)

def parse_and_sample(filepath: Path, sample_rate: float):
    """
    Read OTTO JSONL and sample at session level.
    Keeps ALL events for sampled sessions — preserves session integrity.
    """
    sessions = []
    print(f"Reading {filepath}...")

    with open(filepath, "r") as f:
        for line in tqdm(f, desc="Parsing JSONL"):
            session = json.loads(line.strip())
            if random.random() < sample_rate:
                sessions.append(session)

    print(f"Sampled {len(sessions):,} sessions ({sample_rate*100:.0f}% sample)")
    return sessions


def enrich_session(session: dict) -> dict:
    """
    Add derived fields at ingestion time.
    These become queryable fields in MongoDB before dbt ever runs.
    """
    events      = session.get("events", [])
    event_types = [e["type"] for e in events]

    session["total_events"]  = len(events)
    session["total_clicks"]  = event_types.count("clicks")
    session["total_carts"]   = event_types.count("carts")
    session["total_orders"]  = event_types.count("orders")
    session["converted"]     = session["total_orders"] > 0

    if events:
        timestamps = [e["ts"] for e in events]
        session["session_start_ts"] = min(timestamps)
        session["session_end_ts"]   = max(timestamps)
        session["duration_seconds"] = (max(timestamps) - min(timestamps)) / 1000
    
    session["_ingested_at"] = __import__("datetime").datetime.utcnow()
    
    return session


def bulk_insert(collection, documents: list):
    """
    Insert in batches — much faster than one-by-one inserts.
    """
    operations = [InsertOne(doc) for doc in documents]
    result = collection.bulk_write(operations, ordered=False)
    return result.inserted_count


def main():
    # Connect to MongoDB
    print("Connecting to MongoDB Atlas...")
    client     = MongoClient(MONGO_URI)
    db         = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    # Drop existing data for clean reload (idempotent)
    collection.drop()
    print(f"Collection '{COLLECTION_NAME}' cleared for fresh load.")

    # Parse and sample
    sessions = parse_and_sample(JSONL_PATH, SAMPLE_RATE)

    # Enrich and insert in batches
    total_inserted = 0
    batch          = []

    print("Inserting into MongoDB...")
    for session in tqdm(sessions, desc="Inserting"):
        enriched = enrich_session(session)
        batch.append(enriched)

        if len(batch) >= BATCH_SIZE:
            total_inserted += bulk_insert(collection, batch)
            batch = []

    # Insert any remaining
    if batch:
        total_inserted += bulk_insert(collection, batch)

    print(f"\n✅ Done. Inserted {total_inserted:,} sessions into MongoDB.")
    print(f"   Database : {DB_NAME}")
    print(f"   Collection: {COLLECTION_NAME}")

    # Quick validation
    sample_doc = collection.find_one()
    print(f"\nSample document:")
    print(json.dumps({
        "session":         sample_doc["session"],
        "total_events":    sample_doc["total_events"],
        "total_clicks":    sample_doc["total_clicks"],
        "total_carts":     sample_doc["total_carts"],
        "total_orders":    sample_doc["total_orders"],
        "converted":       sample_doc["converted"],
        "duration_seconds":sample_doc.get("duration_seconds", 0)
    }, indent=2))

    client.close()


if __name__ == "__main__":
    main()