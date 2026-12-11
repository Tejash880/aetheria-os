from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.database import get_session
from app.core.security import get_current_user
from app.middleware.entitlements import enforce_free_quota, resolve_entitlement
from app.models import (
    Exercise,
    SetType,
    User,
    WorkoutSession,
    WorkoutSet,
    WorkoutTemplate,
)
from app.services.exercise_media import fetch_exercise_media_live, resolve_exercise_media
from app.services.formulas import compute_epley_1rm, compute_strength_burn_kcal

router = APIRouter(prefix="/api/training", tags=["training"])


class CreateSessionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    template_id: Optional[UUID] = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be blank")
        return cleaned


class LogSetRequest(BaseModel):
    session_id: UUID
    exercise_id: UUID
    set_number: int = Field(ge=1, le=50)
    weight_kg: float = Field(ge=0.0, le=1000.0)
    reps: int = Field(ge=1, le=500)
    set_type: SetType = SetType.WORKING
    rir: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    rpe: Optional[float] = Field(default=None, ge=1.0, le=10.0)


class CreateTemplateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    split_tag: str = Field(default="custom", max_length=32)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Template name cannot be blank")
        return cleaned


@router.get("/exercises")
async def list_exercises(muscle: Optional[str] = None, session: AsyncSession = Depends(get_session)):
    exercises = (await session.execute(select(Exercise))).scalars().all()
    if muscle:
        target = muscle.strip().lower()
        exercises = [
            e
            for e in exercises
            if target in [m.lower() for m in e.primary_muscles]
            or target in [m.lower() for m in e.secondary_muscles]
        ]
    return [{**e.model_dump(), "media": resolve_exercise_media(e)} for e in exercises]


@router.get("/exercises/{exercise_id}/media")
async def get_exercise_media_live(
    exercise_id: UUID,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Live Layer 3 media resolver (ExerciseDB -> zero-key Wger -> YouTube -> SVG rig)."""
    ex = (await session.execute(select(Exercise).where(Exercise.id == exercise_id))).scalar_one_or_none()
    if not ex:
        raise HTTPException(status_code=404, detail="Exercise not found")
    return await fetch_exercise_media_live(ex)


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_workout_session(
    payload: CreateSessionRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    ws = WorkoutSession(user_id=user.id, title=payload.title, template_id=payload.template_id)
    session.add(ws)
    await session.commit()
    await session.refresh(ws)
    return ws


@router.post("/templates")
async def create_workout_template(
    payload: CreateTemplateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    _, ent = await resolve_entitlement(session, user)
    await enforce_free_quota(session, user, ent, "workout_templates")

    tpl = WorkoutTemplate(user_id=user.id, name=payload.name, split_tag=payload.split_tag)
    session.add(tpl)
    await session.commit()
    await session.refresh(tpl)
    return tpl


@router.post("/sets")
async def log_workout_set(
    payload: LogSetRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    ws = (
        await session.execute(
            select(WorkoutSession).where(
                WorkoutSession.id == payload.session_id,
                WorkoutSession.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if not ws:
        raise HTTPException(status_code=404, detail="Workout session not found")

    ex = (await session.execute(select(Exercise).where(Exercise.id == payload.exercise_id))).scalar_one_or_none()
    if not ex:
        raise HTTPException(status_code=404, detail="Exercise not found")

    est_1rm = compute_epley_1rm(payload.weight_kg, payload.reps)

    # Tenant-isolated PR detection excluding warmup sets from baseline
    prev_sets = (
        await session.execute(
            select(WorkoutSet)
            .join(WorkoutSession, WorkoutSet.session_id == WorkoutSession.id)
            .where(
                WorkoutSession.user_id == user.id,
                WorkoutSet.exercise_id == payload.exercise_id,
                WorkoutSet.set_type != SetType.WARMUP,
            )
        )
    ).scalars().all()
    prev_best = max((s.estimated_1rm_kg for s in prev_sets), default=0.0)
    is_pr = payload.set_type != SetType.WARMUP and est_1rm > prev_best

    new_set = WorkoutSet(
        session_id=ws.id,
        exercise_id=ex.id,
        set_number=payload.set_number,
        set_type=payload.set_type,
        weight_kg=payload.weight_kg,
        reps=payload.reps,
        rir=payload.rir,
        rpe=payload.rpe,
        estimated_1rm_kg=est_1rm,
        is_pr=is_pr,
    )
    session.add(new_set)

    ws.total_tonnage_kg = round(ws.total_tonnage_kg + payload.weight_kg * payload.reps, 1)
    recomputed_burn = compute_strength_burn_kcal(
        user.body_weight_kg,
        ex.base_met,
        max(ws.active_duration_min, 35.0),
        ws.total_tonnage_kg,
        ex.category,
        payload.rpe or 8.0,
    )
    ws.estimated_burn_kcal = max(ws.estimated_burn_kcal, recomputed_burn)
    if is_pr:
        ws.training_xp_awarded += 150
    session.add(ws)
    await session.commit()
    return {
        "set_id": str(new_set.id),
        "estimated_1rm_kg": est_1rm,
        "is_pr": is_pr,
        "session_tonnage_kg": ws.total_tonnage_kg,
        "estimated_burn_kcal": ws.estimated_burn_kcal,
    }
