"""Short-lived previews for this single-process app. Only the server holds quiz keys."""
from threading import Lock
from time import monotonic
import secrets
from fastapi import HTTPException

_lock = Lock()
_pending = {}


def remember(owner, plan_id, week, revision, candidate):
    token = secrets.token_urlsafe(24)
    with _lock:
        for key,record in list(_pending.items()):
            if record[0] <= monotonic() or key == owner:
                del _pending[key]
        _pending[owner] = (monotonic()+600,token,plan_id,week,revision,candidate)
    return token


def recall(owner,plan_id,week,token):
    with _lock:
        record = _pending.get(owner)
        if not record or record[0] <= monotonic() or record[2:4] != (plan_id,week) or not secrets.compare_digest(record[1],token):
            raise HTTPException(409,"Preview expired. Generate a new preview.")
        return record[4],record[5]


def discard(owner,token=None):
    with _lock:
        if owner in _pending and (token is None or _pending[owner][1]==token):
            del _pending[owner]
