"""GitHub App installation token with automatic refresh (server-side only)."""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

_CACHE: dict = {"token": "", "expires_at": 0}

API = "https://api.github.com"


def _cloud_production() -> bool:
    return os.environ.get("SKILLRIVET_CLOUD_HOST", "").strip() == "1" or bool(
        os.environ.get("RAILWAY_ENVIRONMENT", "").strip()
    )


def _allow_legacy_pat() -> bool:
    return os.environ.get("SKILLRIVET_ALLOW_LEGACY_GITHUB_TOKEN", "").strip() == "1"


def _read_private_key() -> str:
    import base64

    b64 = os.environ.get("SKILLRIVET_GITHUB_APP_PRIVATE_KEY_B64", "").strip()
    if b64:
        try:
            return base64.b64decode(b64).decode("utf-8")
        except Exception:
            return ""
    pem = os.environ.get("SKILLRIVET_GITHUB_APP_PRIVATE_KEY", "").strip()
    if pem:
        if "BEGIN" in pem and "\n" not in pem and "\\n" in pem:
            return pem.replace("\\n", "\n")
        if pem.startswith("base64:"):
            try:
                return base64.b64decode(pem[7:]).decode("utf-8")
            except Exception:
                return ""
        if "BEGIN" in pem and len(pem) > 200:
            return pem.replace("\\n", "\n")
        # Railway / Windows CLI often truncates multiline PEM — ignore short broken values.
        if "BEGIN" in pem and len(pem) < 200:
            pem = ""
    if pem:
        return pem.replace("\\n", "\n")
    path = os.environ.get("SKILLRIVET_GITHUB_APP_PRIVATE_KEY_PATH", "").strip()
    if path and Path(path).is_file():
        return Path(path).read_text(encoding="utf-8")
    return ""


def _jwt_for_app(app_id: str, private_key: str) -> str:
    try:
        import jwt  # PyJWT — optional dependency
    except ImportError:
        raise RuntimeError("PyJWT required for GitHub App auth (pip install PyJWT cryptography)")
    now = int(time.time())
    payload = {"iat": now - 60, "exp": now + 9 * 60, "iss": app_id}
    return jwt.encode(payload, private_key, algorithm="RS256")


def _post(path: str, token: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"{API}{path}",
        data=data,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "SkillRivet-Assessment-Engine/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
            **({"Content-Type": "application/json"} if data else {}),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=60) as resp:
        return json.loads(resp.read().decode())


def refresh_installation_token(force: bool = False) -> str:
    """Return valid installation token; refresh if expired or force=True."""
    global _CACHE
    now = time.time()
    if not force and _CACHE["token"] and _CACHE["expires_at"] > now + 120:
        return _CACHE["token"]

    app_id = os.environ.get("SKILLRIVET_GITHUB_APP_ID", "").strip()
    installation_id = os.environ.get("SKILLRIVET_GITHUB_APP_INSTALLATION_ID", "").strip()
    key = _read_private_key()
    if not (app_id and installation_id and key):
        if _cloud_production() and not _allow_legacy_pat():
            return ""
        static = os.environ.get("SKILLRIVET_GITHUB_APP_TOKEN", "").strip()
        if static and (_allow_legacy_pat() or not _cloud_production()):
            _CACHE = {"token": static, "expires_at": now + 3600}
            return static
        return ""

    jwt_token = _jwt_for_app(app_id, key)
    if isinstance(jwt_token, bytes):
        jwt_token = jwt_token.decode()
    resp = _post(f"/app/installations/{installation_id}/access_tokens", jwt_token)
    tok = resp.get("token", "")
    exp = resp.get("expires_at", "")
    expires_at = now + 3600
    if exp:
        from datetime import datetime, timezone

        expires_at = datetime.fromisoformat(exp.replace("Z", "+00:00")).timestamp()
    _CACHE = {"token": tok, "expires_at": expires_at}
    return tok


def resolve_github_token() -> str:
    return refresh_installation_token(force=False)