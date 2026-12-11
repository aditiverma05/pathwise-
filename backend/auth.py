"""Password authentication and revocable, server-side sessions."""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from database import get_db

router = APIRouter(prefix="/api/auth")
COOKIE = "pathwise_session"
LEGACY_COOKIE = "curriculum_session"
DAYS = 7


def session_token(request):
    return request.cookies.get(COOKIE) or request.cookies.get(LEGACY_COOKIE)


class Credentials(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: SecretStr = Field(min_length=8, max_length=128)


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64*1024*1024)


def token_key(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(request: Request, db: Database = Depends(get_db)):
    token = session_token(request)
    session = db.sessions.find_one({"_id": token_key(token), "expires": {"$gt": datetime.now(timezone.utc)}}) if token else None
    if not session:
        raise HTTPException(401, "Sign in to continue.")
    return session["email"]


def start_session(email, request, response, db):
    db.sessions.create_index("expires", expireAfterSeconds=0)
    token = secrets.token_urlsafe(32)
    db.sessions.insert_one({"_id": token_key(token), "email": email,
                            "expires": datetime.now(timezone.utc) + timedelta(days=DAYS)})
    previous = session_token(request)
    if previous:
        db.sessions.delete_one({"_id":token_key(previous)})
    response.delete_cookie(LEGACY_COOKIE,path="/api")
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https" or os.getenv("COOKIE_SECURE") == "1",
                        max_age=DAYS*86400, path="/api")
    return {"email": email}


@router.post("/register", status_code=201)
def register(body: Credentials, request: Request, response: Response, db: Database = Depends(get_db)):
    email = body.email.casefold()
    salt = secrets.token_bytes(16)
    try:
        db.users.insert_one({"_id": email, "email":email, "salt": salt, "hash": password_hash(body.password.get_secret_value(), salt)})
    except DuplicateKeyError:
        raise HTTPException(409, "An account already uses this email.")
    return start_session(email, request, response, db)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db: Database = Depends(get_db)):
    email = body.email.casefold()
    user = db.users.find_one({"_id": email})
    candidate = password_hash(body.password.get_secret_value(), user["salt"] if user else bytes(16))
    if not user or not hmac.compare_digest(candidate, user["hash"]):
        raise HTTPException(401, "Email or password is incorrect.")
    return start_session(email, request, response, db)


@router.get("/me")
def me(email: str = Depends(current_user), db: Database = Depends(get_db)):
    user = db.users.find_one({"_id":email})
    return {"email": email, "display_name": user.get("display_name", email.split("@")[0])}


@router.post("/logout")
def logout(request: Request, response: Response, db: Database = Depends(get_db)):
    token = session_token(request)
    if token:
        db.sessions.delete_one({"_id": token_key(token)})
    response.delete_cookie(COOKIE, path="/api")
    response.delete_cookie(LEGACY_COOKIE, path="/api")
    return {"signed_out": True}
