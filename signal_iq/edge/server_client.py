"""
signal_iq/edge/server_client.py
---------------------------------
Edge -> central server link.  Reports status once a second and receives
operator commands in the response.  A dead server never stops the edge: the
intersection keeps running on its own, retries every few seconds, and resumes
reporting when the server returns.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

import requests

logger = logging.getLogger(__name__)

RETRY_OFFLINE_S = 5.0


class ServerClient:
    def __init__(self, base_url: str, timeout: float = 0.5) -> None:
        self.url = base_url.rstrip("/") + "/edge/report"
        self.timeout = timeout
        self.session = requests.Session()
        self.online: Optional[bool] = None
        self._last_try = 0.0
        self.last_reply: dict = {}         # full server reply (command plus configuration such as lane regions)

    def report(self, payload: dict) -> Optional[dict]:
        """Send status; return the server's pending command (or None)."""
        now = time.monotonic()
        if self.online is False and now - self._last_try < RETRY_OFFLINE_S:
            return None
        self._last_try = now
        try:
            r = self.session.post(self.url, json=payload, timeout=self.timeout)
            r.raise_for_status()
            if not self.online:
                logger.info("Central server reachable.")
            self.online = True
            self.last_reply = r.json()
            return self.last_reply.get("command")
        except requests.RequestException as exc:
            if self.online is not False:
                logger.warning("Central server unreachable (%s) - continuing autonomously.", exc.__class__.__name__)
            self.online = False
            return None
