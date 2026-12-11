from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.config import get_settings
from app.core.database import get_session
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

_DEV_ENVIRONMENTS = {"development", "test", "local"}
_DEFAULT_DEV_SECRET = "dev-obsidian-telemetry-secret-change-in-prod"
_DEFAULT_DEV_WEBHOOKS = {"dev-webhook-secret", "dev-rc-auth", ""}


def assert_secure_config() -> None:
    """Fail-closed startup check preventing weak/default JWT and webhook secrets in production."""
    current = get_settings()
    if current.environment.lower() not in _DEV_ENVIRONMENTS:
        secret = current.jwt_secret.strip()
        if len(secret) < 32 or secret == _DEFAULT_DEV_SECRET:
            raise RuntimeError("Insecure JWT_SECRET configured for non-development environment")
        if current.web_mor_webhook_secret.strip() in _DEFAULT_DEV_WEBHOOKS:
            raise RuntimeError("Insecure WEB_MOR_WEBHOOK_SECRET configured for non-development environment")
        if current.revenuecat_webhook_auth.strip() in _DEFAULT_DEV_WEBHOOKS:
            raise RuntimeError("Insecure REVENUECAT_WEBHOOK_AUTH configured for non-development environment")


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > 72:
        raise ValueError("Password exceeds 72-byte bcrypt limit")
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    raw = plain_password.encode("utf-8")
    if len(raw) > 72:
        return False
    return bcrypt.checkpw(raw, hashed_password.encode("utf-8"))


def create_access_token(user_id: UUID, expires_delta: Optional[timedelta] = None) -> str:
    current = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=current.access_token_expire_minutes))
    payload = {
        "sub": str(user_id),
        "iss": "aetheria-os",
        "iat": int(now.timestamp()),
        "exp": expire,
    }
    return jwt.encode(payload, current.jwt_secret, algorithm=current.jwt_algorithm)


def decode_access_token_user_id(token: str) -> UUID:
    current = get_settings()
    payload = jwt.decode(
        token,
        current.jwt_secret,
        algorithms=[current.jwt_algorithm],
        issuer="aetheria-os",
    )
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise ValueError("Missing subject")
    return UUID(user_id_str)


async def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    headers = {"WWW-Authenticate": "Bearer"}
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers=headers,
        )
    try:
        user_id = decode_access_token_user_id(token)
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers=headers,
        ) from exc

    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user",
            headers=headers,
        )
    return user
