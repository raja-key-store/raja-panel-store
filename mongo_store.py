import os
from pathlib import Path
from contextlib import contextmanager

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, ReturnDocument
from pymongo.collation import Collation

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.environ.get("MONGODB_URI", "").strip()
MONGODB_DB_NAME = os.environ.get("MONGODB_DB_NAME", "raja_panel_store").strip()

if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is missing from .env")

client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=15000,
    connectTimeoutMS=15000,
)

client.admin.command("ping")
db = client[MONGODB_DB_NAME]

users = db["users"]
products = db["products"]
orders = db["orders"]
keys_stock = db["keys_stock"]
admin_logs = db["admin_logs"]
referral_rewards = db["referral_rewards"]
site_settings = db["site_settings"]
counters = db["counters"]


def next_id(collection_name, session=None):
    result = counters.find_one_and_update(
        {"_id": collection_name},
        {"$inc": {"value": 1}},
        return_document=ReturnDocument.AFTER,
        session=session,
    )
    if result is None:
        raise RuntimeError(
            f"ID counter for {collection_name} is not initialized. "
            "Run ensure_indexes() before accepting requests."
        )
    return result["value"]


@contextmanager
def transaction():
    with client.start_session() as session:
        with session.start_transaction():
            yield session


def initialize_counters():
    collection_names = (
        "users", "products", "orders", "keys_stock",
        "admin_logs", "referral_rewards"
    )
    for name in collection_names:
        latest = db[name].find_one(
            {},
            sort=[("id", -1)],
            projection={"id": 1},
        )
        max_id = int(latest.get("id", 0)) if latest else 0
        counters.update_one(
            {"_id": name},
            {"$max": {"value": max_id}},
            upsert=True,
        )


def ensure_indexes():
    initialize_counters()
    users.create_index(
        [("username", ASCENDING)],
        unique=True,
        collation=Collation(locale="en", strength=2),
        name="unique_username_case_insensitive",
    )
    users.create_index(
        [("referral_code", ASCENDING)],
        unique=True,
        name="unique_referral_code",
    )
    users.create_index(
        [("google_sub", ASCENDING)],
        unique=True,
        partialFilterExpression={"google_sub": {"$type": "string"}},
        name="unique_google_sub",
    )
    referral_rewards.create_index(
        [("referred_user_id", ASCENDING)],
        unique=True,
        name="unique_referred_reward",
    )
    keys_stock.create_index(
        [("product_name", ASCENDING), ("plan", ASCENDING), ("assigned_to", ASCENDING)],
        name="stock_lookup",
    )
    orders.create_index(
        [("user_id", ASCENDING), ("id", ASCENDING)],
        name="user_orders",
    )


if __name__ == "__main__":
    ensure_indexes()
    print("SUCCESS: MongoDB helper connected.")
    print("DATABASE:", db.name)
    print("COLLECTIONS:", len(db.list_collection_names()))
    client.close()
