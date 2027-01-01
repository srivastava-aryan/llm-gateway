import hashlib
import os
import secrets

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from .store import store

admin = APIRouter(prefix="/admin")


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def bearer(header: str) -> str:
    scheme, _, token = header.partition(" ")
    return token if scheme.lower() == "bearer" else ""


class NewKey(BaseModel):
    rpm: int = Field(60, gt=0)
    token_budget: int = Field(100_000, gt=0)


@admin.post("/keys", status_code=201)
async def create_key(body: NewKey, authorization: str = Header("")):
    expected = os.getenv("ADMIN_KEY", "")
    given = bearer(authorization)
    if not expected or not secrets.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(401, "Invalid admin key")
    key = "gw-" + secrets.token_urlsafe(32)
    await store.create_key(hash_key(key), body.rpm, body.token_budget)
    return {"key": key, "rpm": body.rpm, "token_budget": body.token_budget}


async def require_key(authorization: str = Header("")) -> str:
    """Return the key hash if the caller is allowed to make a request."""
    key_hash = hash_key(bearer(authorization))
    limits = await store.get_key(key_hash)
    if not limits:
        raise HTTPException(401, "Invalid API key")
    if await store.get_used(key_hash) >= limits["budget"]:
        raise HTTPException(429, "Token budget exhausted")
    if await store.hit(key_hash) > limits["rpm"]:
        raise HTTPException(429, "Rate limit exceeded")
    return key_hash
