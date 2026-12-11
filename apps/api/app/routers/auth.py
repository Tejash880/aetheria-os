from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.database import get_session
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.middleware.entitlements import bootstrap_reverse_trial, resolve_entitlement
from app.models import User
from app.services.seed_demo import seed_demo_workspace

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=120)

    @field_validator("password")
    @classmethod
    def check_password_utf8_bytes(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 UTF-8 bytes")
        return v

    @field_validator("full_name")
    @classmethod
    def strip_and_require_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank")
        return cleaned


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: AsyncSession = Depends(get_session)):
    normalized_email = payload.email.strip().lower()
    existing = (await session.execute(select(User).where(User.email == normalized_email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    session.add(user)
    await session.flush()
    await bootstrap_reverse_trial(session, user)

    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user_id": str(user.id), "tier": "pro_trial"}


@router.post("/login")
async def login(payload: LoginRequest, session: AsyncSession = Depends(get_session)):
    normalized_email = payload.email.strip().lower()
    user = (await session.execute(select(User).where(User.email == normalized_email))).scalar_one_or_none()
    if (
        not user
        or not user.is_active
        or not user.hashed_password
        or not verify_password(payload.password, user.hashed_password)
    ):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    _, ent = await resolve_entitlement(session, user)
    token = create_access_token(user.id)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.id),
        "tier": ent.tier.value,
        "trial_days_remaining": ent.trial_days_remaining,
    }


@router.get("/me")
async def me(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    sub, ent = await resolve_entitlement(session, user)
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "targets": {
            "calories": user.target_calories,
            "protein_g": user.target_protein_g,
            "carbs_g": user.target_carbs_g,
            "fats_g": user.target_fats_g,
            "eat_back_mode": user.eat_back_mode.value,
        },
        "entitlement": {
            "tier": ent.tier.value,
            "is_pro": ent.is_pro,
            "is_trial": ent.is_trial,
            "trial_days_remaining": ent.trial_days_remaining,
            "milestone_modal": ent.milestone_modal,
            "provider": sub.provider.value,
        },
    }


@router.post("/seed-demo")
async def trigger_demo_seed(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await seed_demo_workspace(session, user)
