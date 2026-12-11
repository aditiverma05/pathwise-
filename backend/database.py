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


_indexed = set()


def get_db() -> Database:
    """FastAPI dependency returning the configured MongoDB database."""
    db_name = os.getenv("DB_NAME", "adaptive_curriculum")
    db = get_client()[db_name]
    if db_name not in _indexed:
        ensure_indexes(db)
        _indexed.add(db_name)
    return db


def serialize_plan(doc: dict) -> dict:
    """Convert a MongoDB plan document's _id to a string id field."""
    result = dict(doc)
    if "_id" in result:
        result["id"] = str(result.pop("_id"))
    return result

def ensure_indexes(db):
    # Registered email is already the unique user _id in earlier databases.
    for u in db.users.find({"email":{"$exists":False}},{"_id":1}):
        db.users.update_one({"_id":u["_id"]},{"$set":{"email":u["_id"]}})
    db.users.create_index("email",unique=True)
    for p in db.plans.find({"owner":{"$exists":True},"owner_id":{"$exists":False}},{"_id":1,"owner":1}):
        db.plans.update_one({"_id":p["_id"]},{"$set":{"owner_id":p["owner"]}})
    # Earlier versions recorded adaptations (which imply completion) in history.
    for p in db.plans.find({"weeks.0.status":{"$exists":False}},{"weeks":1,"history":1}):
        completed={h["completed_week"]:h.get("at") for h in p.get("history",[]) if "completed_week" in h}
        for i,w in enumerate(p["weeks"]):
            if "status" in w:
                continue
            status = "completed" if w["week"] in completed else "in_progress" if w.get("quiz_result") else "not_started"
            prefix=f"weeks.{i}."
            db.plans.update_one({"_id":p["_id"],prefix+"status":{"$exists":False}},
                                {"$set":{prefix+"status":status,prefix+"completed_at":completed.get(w["week"]),
                                         prefix+"task_done":[False]*len(w["assignment"]["tasks"]),prefix+"notes":w.get("notes","")}})
    db.plans.create_index([("owner_id",1),("updated_at",-1)])
    db.plans.create_index([("owner",1),("updated_at",-1)])
    db.activity.create_index([("user_id",1),("at",-1)])
    db.shares.create_index("token",unique=True)
    db.sessions.create_index("expires",expireAfterSeconds=0)
