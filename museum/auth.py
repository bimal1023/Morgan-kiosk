"""
Staff login (SR-F5, SR-NF4: only logged-in staff can change content).

Owner: shared

Passwords are never stored as plain text: we store a random "salt" and a
PBKDF2 hash. Logged-in staff get a random session token in a cookie.
"""

import hashlib
import hmac
import secrets
import threading
import time

SESSION_SECONDS = 60 * 60  # staff are logged out after 1 hour
HASH_ROUNDS = 100_000


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), HASH_ROUNDS)
    return salt, digest.hex()


def check_password(password, salt, expected_hash):
    _, actual = hash_password(password, salt)
    return hmac.compare_digest(actual, expected_hash)  # constant-time comparison


class SessionStore:
    """Keeps track of logged-in staff. Safe to use from many threads."""

    def __init__(self):
        self._sessions = {}
        self._lock = threading.Lock()

    def create(self, username):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = (username, time.time() + SESSION_SECONDS)
        return token

    def get(self, token):
        if not token:
            return None
        with self._lock:
            entry = self._sessions.get(token)
            if entry is None:
                return None
            username, expires = entry
            if time.time() > expires:
                del self._sessions[token]
                return None
            return username

    def delete(self, token):
        with self._lock:
            self._sessions.pop(token, None)
