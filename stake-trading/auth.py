"""
Stake (stake.com.au) Authentication
Handles login, session management, and token refresh.
"""

import json
import os
import time
from pathlib import Path

import requests

STAKE_API_BASE = "https://global-prd-api.stake.com"
SESSION_FILE = Path.home() / ".stake_session.json"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Stake-Session-Type": "customer",
}


class StakeAuth:
    def __init__(self):
        self.session_token: str | None = None
        self._http = requests.Session()
        self._http.headers.update(HEADERS)

    def login(self, email: str, password: str, otp: str | None = None) -> str:
        """
        Authenticate with Stake and return the session token.
        Pass otp if your account has two-factor authentication enabled.
        """
        payload: dict = {
            "username": email,
            "password": password,
            "rememberMeDays": "30",
        }
        if otp:
            payload["otp"] = otp

        resp = self._http.post(
            f"{STAKE_API_BASE}/users/accounts/sessions",
            json=payload,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        token = data.get("sessionKey") or data.get("token")
        if not token:
            raise ValueError(f"Login failed — unexpected response: {data}")

        self.session_token = token
        self._http.headers["Stake-Session-Key"] = token
        self._save_session(token)
        return token

    def load_saved_session(self) -> bool:
        """Load a previously saved session token. Returns True if found."""
        if SESSION_FILE.exists():
            try:
                data = json.loads(SESSION_FILE.read_text())
                token = data.get("token")
                saved_at = data.get("saved_at", 0)
                # Sessions expire after ~30 days
                if token and (time.time() - saved_at) < 29 * 86400:
                    self.session_token = token
                    self._http.headers["Stake-Session-Key"] = token
                    return True
            except (json.JSONDecodeError, KeyError):
                pass
        return False

    def logout(self) -> None:
        """Invalidate the current session on the server."""
        if not self.session_token:
            return
        self._http.delete(
            f"{STAKE_API_BASE}/users/accounts/sessions/{self.session_token}",
            timeout=10,
        )
        self.session_token = None
        self._http.headers.pop("Stake-Session-Key", None)
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()

    def _save_session(self, token: str) -> None:
        SESSION_FILE.write_text(
            json.dumps({"token": token, "saved_at": time.time()})
        )
        SESSION_FILE.chmod(0o600)  # owner-only read/write

    @property
    def http(self) -> requests.Session:
        if not self.session_token:
            raise RuntimeError("Not authenticated — call login() first.")
        return self._http
