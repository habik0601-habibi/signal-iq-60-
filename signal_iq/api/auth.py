"""
signal_iq/api/auth.py
-----------------------
Dashboard login with three roles (viewer < operator < admin).

* Passwords are stored as salted PBKDF2-SHA256 hashes in ``data/users.json``.
* A login returns a signed token (HMAC-SHA256 over username, role and expiry)
  that the dashboard sends as ``Authorization: Bearer <token>``.  Download links
  (CSV / PDF) may pass it as ``?token=`` instead.
* Viewers can watch and read history; operators can also override signals and
  call emergency priority; admins can also list users.

Only the standard library is used, so there is nothing extra to install.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Optional

from signal_iq.config import DEFAULT_USERS, ROLES, TOKEN_HOURS

logger = logging.getLogger(__name__)

_ITERATIONS = 200_000


def hash_password(password: str, salt: Optional[bytes] = None) -> dict:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return {"salt": salt.hex(), "hash": digest.hex()}


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def role_at_least(role: str, needed: str) -> bool:
    return role in ROLES and ROLES.index(role) >= ROLES.index(needed)


class UserStore:
    """Users file + token signing key.  Creates the demo accounts on first start."""

    def __init__(self, users_path: str, secret_path: str, create_defaults: bool = True) -> None:
        self.users_path = Path(users_path)
        self.secret_path = Path(secret_path)
        self.users: dict[str, dict] = {}
        self._secret = self._load_secret()
        self._load(create_defaults)

    def _load_secret(self) -> bytes:
        if self.secret_path.is_file():
            return bytes.fromhex(self.secret_path.read_text().strip())
        key = secrets.token_bytes(32)
        self.secret_path.parent.mkdir(parents=True, exist_ok=True)
        self.secret_path.write_text(key.hex())
        return key

    def _load(self, create_defaults: bool) -> None:
        if self.users_path.is_file():
            self.users = json.loads(self.users_path.read_text())
            return
        if create_defaults:
            for name, (password, role) in DEFAULT_USERS.items():
                self.users[name] = {**hash_password(password), "role": role}
            self.save()
            logger.warning("Created demo accounts (%s) in %s - change the passwords before deployment.",
                           ", ".join(DEFAULT_USERS), self.users_path)

    def save(self) -> None:
        self.users_path.parent.mkdir(parents=True, exist_ok=True)
        self.users_path.write_text(json.dumps(self.users, indent=2))

    def set_user(self, name: str, password: str, role: str) -> None:
        if role not in ROLES:
            raise ValueError(f"role must be one of {ROLES}")
        self.users[name] = {**hash_password(password), "role": role}
        self.save()

    def remove_user(self, name: str) -> bool:
        if self.users.pop(name, None) is None:
            return False
        self.save()
        return True

    def check(self, name: str, password: str) -> Optional[str]:
        """Return the user's role if the password is right, else None."""
        user = self.users.get(name)
        if user is None:
            hash_password(password)      # same cost either way, so timing does not reveal valid names
            return None
        digest = hash_password(password, bytes.fromhex(user["salt"]))["hash"]
        return user["role"] if hmac.compare_digest(digest, user["hash"]) else None

    # ------------------------------------------------------------------
    # Tokens
    # ------------------------------------------------------------------

    def issue(self, name: str, role: str, hours: float = TOKEN_HOURS) -> str:
        body = _b64(json.dumps({"u": name, "r": role, "exp": time.time() + hours * 3600}).encode())
        sig = _b64(hmac.new(self._secret, body.encode(), hashlib.sha256).digest())
        return f"{body}.{sig}"

    def verify(self, token: str) -> Optional[dict]:
        """``{"username", "role"}`` for a valid, unexpired token whose user still exists; else None."""
        try:
            body, sig = token.split(".")
            good = _b64(hmac.new(self._secret, body.encode(), hashlib.sha256).digest())
            if not hmac.compare_digest(sig, good):
                return None
            data = json.loads(_unb64(body))
        except (ValueError, json.JSONDecodeError):
            return None
        if data.get("exp", 0) < time.time() or data.get("u") not in self.users:
            return None
        return {"username": data["u"], "role": self.users[data["u"]]["role"]}
