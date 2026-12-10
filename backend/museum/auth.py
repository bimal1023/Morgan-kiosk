"""Staff passwords (salted PBKDF2) and in-memory login sessions."""

import hashlib
import hmac
import secrets
import threading
import time

SESSION_SECONDS = 60 * 60
HASH_ROUNDS = 100_000


def _pbkdf2_sha256(password, salt, rounds):
    # Same result as hashlib.pbkdf2_hmac, for Pythons built without it (the browser demo).
    mac = hmac.new(password, digestmod=hashlib.sha256)

    def prf(data):
        m = mac.copy()
        m.update(data)
        return m.digest()

    u = prf(salt + b"\x00\x00\x00\x01")
    total = int.from_bytes(u, "big")
    for _ in range(rounds - 1):
        u = prf(u)
        total ^= int.from_bytes(u, "big")
    return total.to_bytes(32, "big")


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    pbkdf2 = getattr(hashlib, "pbkdf2_hmac", None)
    args = (password.encode("utf-8"), bytes.fromhex(salt), HASH_ROUNDS)
    digest = pbkdf2("sha256", *args) if pbkdf2 else _pbkdf2_sha256(*args)
    return salt, digest.hex()


def check_password(password, salt, expected_hash):
    _, actual = hash_password(password, salt)
    return hmac.compare_digest(actual, expected_hash)


class SessionStore:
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
