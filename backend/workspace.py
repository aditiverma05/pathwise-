"""Private account settings and cross-plan learning summaries."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, Response, Request
from pydantic import BaseModel, Field, SecretStr
from pymongo.database import Database

from auth import COOKIE, LEGACY_COOKIE, session_token, current_user, password_hash, token_key
from database import get_db

router = APIRouter(prefix="/api")


def day(value):
    return date.fromisoformat(str(value)[:10])


def dates(plan, week):
    if not plan.get("start_date"):
        return None, None
    start = day(plan["start_date"]) + timedelta(weeks=week-1)
    return start, start + timedelta(days=6)


def summary(plans, events, today=None):
    today = today or datetime.now(timezone.utc).date()
    scores, levels, schedule = [], [], []
    weak = Counter()
    days = Counter(day(e["at"]) for e in events)
    streak = 0
    cursor = today if today in days else today - timedelta(days=1)
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    longest = run = 0
    prev = None
    for d in sorted(days):
        run = run+1 if prev and (d-prev).days == 1 else 1
        longest = max(longest, run)
        prev = d
    next_week = None
    done = active = 0
    achievements = set()
    monday = today-timedelta(days=today.weekday())
    for p in plans:
        achievements.add("First plan")
        complete = 0
        previous_down = False
        for h in p.get("history", []):
            if h["new_level"] != h["old_level"]:
                levels.append(f'{p["title"]} · {h["old_level"]} → {h["new_level"]}')
            if previous_down and h["action"] == "challenge":
                achievements.add("Comeback")
            previous_down = h["action"] == "simplify"
            weak.update(h.get("weak_topics", []))
        for w in p["weeks"]:
            if w.get("status") == "completed":
                complete += 1
            elif next_week is None:
                next_week = {"id": str(p["_id"]), "week": w["week"], "title": p["title"]}
            start, end = dates(p,w["week"])
            if start and start <= monday+timedelta(days=6) and end >= monday:
                schedule.append({"id":str(p["_id"]),"title":p["title"],"week":w["week"],"start":start,"end":end})
            result = w.get("quiz_result")
            if result:
                scores.append((result["at"], result["score"]))
                weak.update(result.get("weak_topics", []))
                achievements.add("First quiz")
                if result["score"] == 100:
                    achievements.add("Perfect quiz")
        done += complete
        if complete == len(p["weeks"]):
            achievements.add("Plan completed")
        else:
            active += 1
    for count in (3,7):
        if longest >= count:
            achievements.add(f"{count}-day streak")
    values = [s for _,s in sorted(scores)]
    return {"stats":{"Active plans":active,"Weeks completed":done,"Average quiz score":str(round(sum(values)/len(values)))+"%" if values else None,"Current streak":streak},
            "next":next_week,"recent":[{"type":e["type"],"at":e["at"]} for e in events[:5]],
            "schedule":schedule,"achievements":sorted(achievements),"scores":values,"levels":levels,
            "weak_topics":weak.most_common(10),"days":[{"date":today-timedelta(days=i),"count":days[today-timedelta(days=i)]} for i in reversed(range(84))]}


@router.get("/dashboard")
def dashboard(owner: str=Depends(current_user), db: Database=Depends(get_db)):
    return summary(db.plans.find({"owner":owner}).sort("updated_at",-1),list(db.activity.find({"user_id":owner}).sort("at",-1)))


class Profile(BaseModel):
    display_name: str = Field(min_length=1,max_length=80)


class Password(BaseModel):
    current_password: SecretStr = Field(max_length=128)


class ChangePassword(Password):
    new_password: SecretStr = Field(min_length=8,max_length=128)


def verify_password(db, owner, body):
    user = db.users.find_one({"_id":owner})
    if not user or not hmac.compare_digest(password_hash(body.current_password.get_secret_value(),user["salt"]),user["hash"]):
        raise HTTPException(403,"Current password is incorrect.")
    return user


@router.patch("/account")
def profile(body: Profile, owner: str=Depends(current_user), db: Database=Depends(get_db)):
    name = body.display_name.strip()
    if not name:
        raise HTTPException(422,"Enter a display name.")
    db.users.update_one({"_id":owner},{"$set":{"display_name":name}})
    return {"display_name":name}


@router.post("/account/password")
def change_password(body: ChangePassword, request: Request, owner: str=Depends(current_user), db: Database=Depends(get_db)):
    old = verify_password(db,owner,body)
    salt = secrets.token_bytes(16)
    result = db.users.update_one({"_id":owner,"hash":old["hash"]},{"$set":{"salt":salt,"hash":password_hash(body.new_password.get_secret_value(),salt)}})
    if not result.matched_count:
        raise HTTPException(409,"Password changed. Try again.")
    db.sessions.delete_many({"email":owner,"_id":{"$ne":token_key(session_token(request))}})
    return {"saved":True}


@router.delete("/account")
def delete_account(body: Password,response: Response, owner: str=Depends(current_user), db: Database=Depends(get_db)):
    verify_password(db, owner, body)
    from previews import discard
    discard(owner)
    db.plans.delete_many({"owner":owner})
    for collection in ("activity","shares","ai_usage"):
        db[collection].delete_many({"user_id":owner})
    db.sessions.delete_many({"email":owner})
    db.users.delete_one({"_id":owner})
    response.delete_cookie(COOKIE,path="/api")
    response.delete_cookie(LEGACY_COOKIE,path="/api")
    return {"deleted":True}
