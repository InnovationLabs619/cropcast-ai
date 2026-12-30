"""Local demo auth: PBKDF2 password hashing + HS256 JWT (stdlib only).
Production path: replace with Supabase Auth (see docs/deployment.md); the
role/ownership checks in the API stay the same, only token verification changes."""
import hashlib, hmac, base64, json, os, time, secrets
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from ..database.db import get_db
from ..models.models import User

SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")

def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000)
    return f"pbkdf2${salt}${dk.hex()}"

def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, hexdk = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000)
        return hmac.compare_digest(dk.hex(), hexdk)
    except Exception:
        return False

def _b64(b: bytes) -> str: return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def _ub64(s: str) -> bytes: return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def create_token(user: User) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64(json.dumps({"sub": user.id, "role": user.role, "exp": int(time.time()) + 86400}).encode())
    sig = _b64(hmac.new(SECRET.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"

def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing bearer token")
    token = authorization[7:]
    try:
        header, payload, sig = token.split(".")
        expected = _b64(hmac.new(SECRET.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            raise ValueError("bad signature")
        data = json.loads(_ub64(payload))
        if data["exp"] < time.time():
            raise ValueError("expired")
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = db.query(User).get(data["sub"])
    if not user or not user.is_active:
        raise HTTPException(401, "User not found or inactive")
    return user

def require_role(*roles):
    def dep(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, f"Requires role: {'/'.join(roles)}")
        if user.role == "officer" and user.verification_status != "approved":
            raise HTTPException(403, "Officer account pending admin approval")
        return user
    return dep
