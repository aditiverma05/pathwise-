"""Persistent rolling-hour reservations. Each upstream request consumes one slot."""
import os
import math
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError


def reserve(db, owner):
    limit = max(1,int(os.getenv("AI_CALLS_PER_HOUR","15")))
    while True:
        now = datetime.now(timezone.utc).timestamp()
        doc = db.ai_usage.find_one({"_id":owner})
        times = [t for t in (doc or {}).get("calls",[]) if t>now-3600]
        if len(times)>=limit:
            wait=max(1,math.ceil(times[0]+3600-now))
            raise HTTPException(429,f"Hourly AI quota reached. Try again in {wait} seconds.",headers={"Retry-After":str(wait)})
        if doc is None:
            try:
                db.ai_usage.insert_one({"_id":owner,"user_id":owner,"version":1,"calls":[now]})
                return
            except DuplicateKeyError:
                continue
        updated=db.ai_usage.update_one({"_id":owner,"version":doc["version"]},{"$set":{"calls":times+[now]},"$inc":{"version":1}})
        if updated.matched_count:
            return
