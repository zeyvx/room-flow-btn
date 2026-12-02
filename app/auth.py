from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, Request, status

from app.db import get_db

_EPHEMERAL_SECRET = secrets.token_bytes(32)


def _session_secret() -> bytes:
    env_secret = os.getenv("SESSION_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    return _EPHEMERAL_SECRET


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"{base64.b64encode(salt).decode('ascii')}:{base64.b64encode(dk).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_b64, dk_b64 = stored_hash.split(":", 1)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(dk_b64)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_session_token(subject: str = "admin", ttl_seconds: int = 43200) -> str:
    payload = {
        "sub": subject,
        "exp": int(time.time()) + ttl_seconds,
        "nonce": secrets.token_hex(8),
    }
    payload_bytes = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    )
    sig = hmac.new(_session_secret(), payload_bytes, hashlib.sha256).digest()
    sig_bytes = base64.urlsafe_b64encode(sig)
    return f"{payload_bytes.decode('ascii')}.{sig_bytes.decode('ascii')}"


def verify_session_token(token: str) -> dict[str, Any] | None:
    try:
        payload_part, sig_part = token.split(".", 1)
        expected_sig = hmac.new(_session_secret(), payload_part.encode("ascii"), hashlib.sha256).digest()
        actual_sig = base64.urlsafe_b64decode(sig_part)
        if not hmac.compare_digest(actual_sig, expected_sig):
            return None
        payload = json.loads(base64.urlsafe_b64decode(payload_part).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


async def get_auth_state() -> dict[str, Any]:
    env_pass = os.getenv("ADMIN_PASSCODE", "").strip()
    if env_pass:
        return {"configured": True, "needs_setup": False, "source": "env"}

    db = await get_db()
    try:
        cur = await db.execute("SELECT value FROM settings WHERE key = 'admin_password_hash'")
        row = await cur.fetchone()
        has_hash = bool(row and row["value"])
        return {"configured": has_hash, "needs_setup": not has_hash, "source": "db" if has_hash else "none"}
    finally:
        await db.close()


async def claim_initial_password(password: str) -> bool:
    env_pass = os.getenv("ADMIN_PASSCODE", "").strip()
    if env_pass:
        return False
    if len(password.strip()) < 4:
        raise ValueError("Пароль должен содержать минимум 4 символа")

    pw_hash = hash_password(password.strip())
    db = await get_db()
    try:
        await db.execute("BEGIN IMMEDIATE")
        cur = await db.execute("SELECT value FROM settings WHERE key = 'admin_password_hash'")
        existing = await cur.fetchone()
        if existing and existing["value"]:
            await db.rollback()
            return False
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_password_hash', ?)",
            (pw_hash,),
        )
        await db.commit()
        return True
    finally:
        await db.close()


async def authenticate_admin(password: str) -> bool:
    env_pass = os.getenv("ADMIN_PASSCODE", "").strip()
    if env_pass:
        return hmac.compare_digest(password, env_pass)

    db = await get_db()
    try:
        cur = await db.execute("SELECT value FROM settings WHERE key = 'admin_password_hash'")
        row = await cur.fetchone()
        if not row or not row["value"]:
            return False
        return verify_password(password, row["value"])
    finally:
        await db.close()


async def require_admin(request: Request) -> dict[str, Any]:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация администратора",
        )
    token = auth_header[7:].strip()
    payload = verify_session_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Сессия истекла или недействительна",
        )
    return payload
