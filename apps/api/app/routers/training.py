from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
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
from app.services.exercise_media import resolve_exercise_media
from app.services.formulas import compute_epley_1rm, compute_strength_burn_kcal

router = APIRouter(prefix="/api/training", tags=["training"])


class LogSetRequest(BaseModel):
    session_id: UUID
    exercise_id: UUID
    set_number: int
    weight_kg: float
    reps: int
    set_type: SetType = SetType.WORKING
    rir: Optional[float] = None
    rpe: Optional[float] = None


class CreateTemplateRequest(BaseModel):
    name: str
    split_tag: str = "custom"


@router.get("/exercises")
async def list_exercises(muscle: Optional[str] = None, session: AsyncSession = Depends(get_session)):
    exercises = (await session.execute(select(Exercise))).scalars().all()
    if muscle:
        exercises = [
            e for e in exercises if muscle in e.primary_muscles or muscle in e.secondary_muscles
        ]
    return [
        {**e.model_dump(), "media": resolve_exercise_media(e)}
        for e in exercises
    ]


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

    # Real-time PR detection against prior sets for this exercise
    prev_sets = (
        await session.execute(
            select(WorkoutSet).where(WorkoutSet.exercise_id == payload.exercise_id)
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
    ws.estimated_burn_kcal = compute_strength_burn_kcal(
        user.body_weight_kg,
        ex.base_met,
        max(ws.active_duration_min, 35.0),
        ws.total_tonnage_kg,
        ex.category,
        payload.rpe or 8.0,
    )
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
