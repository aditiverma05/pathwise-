"""MongoDB connection management and document serialization."""

import os
from pymongo import MongoClient
from pymongo.database import Database

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Create and reuse a single MongoClient instance."""
    global _client
    if _client is None:
        uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db() -> Database:
    """FastAPI dependency returning the configured MongoDB database."""
    db_name = os.getenv("DB_NAME", "adaptive_curriculum")
    return get_client()[db_name]


def serialize_plan(doc: dict) -> dict:
    """Convert a MongoDB plan document's _id to a string id field."""
    result = dict(doc)
    if "_id" in result:
        result["id"] = str(result.pop("_id"))
    return result
