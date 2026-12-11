from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.database import get_session
from app.core.security import get_current_user
from app.middleware.entitlements import (
    EffectiveEntitlement,
    enforce_free_quota,
    require_entitlement,
    resolve_entitlement,
)
from app.models import (
    DayPreset,
    Food,
    MealItem,
    MealLog,
    MealSlot,
    SupplementLog,
    SupplementStack,
    SupplementTiming,
    User,
    WeightState,
)
from app.services.formulas import MICRO_KEYS, MICRO_TARGETS, compute_food_portion
from app.services.open_food_facts import lookup_barcode, search_open_food_facts

router = APIRouter(prefix="/api/nutrition", tags=["nutrition"])


class LogMealRequest(BaseModel):
    food_id: UUID
    quantity_g: float = Field(gt=0.0, le=5000.0)
    weight_state: WeightState = WeightState.RAW
    meal_slot: MealSlot = MealSlot.LUNCH
    logged_date: Optional[date] = None
    title: Optional[str] = Field(default=None, max_length=160)
    energy_score: Optional[int] = Field(default=None, ge=1, le=5)
    clarity_score: Optional[int] = Field(default=None, ge=1, le=5)
    digestion_score: Optional[int] = Field(default=None, ge=1, le=5)
    reflection_tags: list[str] = Field(default_factory=list, max_length=10)


class CreateDayPresetRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=255)
    dietary_mode: str = Field(default="non_veg", max_length=32)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Preset name cannot be blank")
        return cleaned


class CreateSupplementRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    timing_bucket: SupplementTiming = SupplementTiming.WITH_MEAL
    dosage_label: str = Field(min_length=1, max_length=64)
    micros_payload_json: dict[str, float] = Field(default_factory=dict)


@router.get("/foods")
async def list_foods(q: str = "", session: AsyncSession = Depends(get_session)):
    stmt = select(Food)
    if q:
        safe_q = q[:80].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        stmt = stmt.where(Food.name.ilike(f"%{safe_q}%", escape="\\"))
    rows = (await session.execute(stmt.limit(50))).scalars().all()
    return rows


@router.get("/foods/barcode/{barcode}")
async def lookup_food_barcode(
    barcode: str,
    _: User = Depends(get_current_user),
):
    """Live zero-key Open Food Facts barcode lookup."""
    product = await lookup_barcode(barcode)
    if not product:
        raise HTTPException(status_code=404, detail="Barcode not found in Open Food Facts")
    return product


@router.get("/foods/external-search")
async def external_food_search(
    q: str = Query(min_length=2, max_length=80),
    limit: int = Query(default=10, ge=1, le=25),
    _: User = Depends(get_current_user),
):
    """Live zero-key Open Food Facts packaged food search."""
    return {"query": q, "results": await search_open_food_facts(q, limit=limit)}


@router.post("/meals")
async def log_meal(
    payload: LogMealRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    food = (await session.execute(select(Food).where(Food.id == payload.food_id))).scalar_one_or_none()
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    calc = compute_food_portion(food, payload.quantity_g, payload.weight_state)
    meal = MealLog(
        user_id=user.id,
        logged_date=payload.logged_date or date.today(),
        meal_slot=payload.meal_slot,
        title=payload.title or food.name,
        energy_score=payload.energy_score,
        clarity_score=payload.clarity_score,
        digestion_score=payload.digestion_score,
        reflection_tags=payload.reflection_tags,
    )
    session.add(meal)
    await session.flush()

    item = MealItem(
        meal_log_id=meal.id,
        food_id=food.id,
        weight_state=payload.weight_state,
        quantity_g=payload.quantity_g,
        computed_kcal=float(calc["kcal"]),
        computed_protein_g=float(calc["protein_g"]),
        computed_carbs_g=float(calc["carbs_g"]),
        computed_fats_g=float(calc["fats_g"]),
        computed_micros_json=dict(calc["micros"]),  # type: ignore[arg-type]
    )
    session.add(item)
    await session.commit()
    return {"meal_id": str(meal.id), "computed": calc}


@router.post("/presets")
async def create_day_preset(
    payload: CreateDayPresetRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    _, ent = await resolve_entitlement(session, user)
    await enforce_free_quota(session, user, ent, "day_presets")

    preset = DayPreset(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        dietary_mode=payload.dietary_mode,
    )
    session.add(preset)
    await session.commit()
    await session.refresh(preset)
    return preset


@router.get("/supplements")
async def list_supplements(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.execute(
            select(SupplementStack).where(
                SupplementStack.user_id == user.id,
                SupplementStack.is_active == True,  # noqa: E712
            )
        )
    ).scalars().all()
    return rows


@router.post("/supplements", status_code=status.HTTP_201_CREATED)
async def create_supplement(
    payload: CreateSupplementRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    supp = SupplementStack(
        user_id=user.id,
        name=payload.name.strip(),
        timing_bucket=payload.timing_bucket,
        dosage_label=payload.dosage_label.strip(),
        micros_payload_json=payload.micros_payload_json,
    )
    session.add(supp)
    await session.commit()
    await session.refresh(supp)
    return supp


@router.post("/supplements/{supplement_id}/toggle")
async def toggle_supplement_today(
    supplement_id: UUID,
    target_date: Optional[date] = None,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    supp = (
        await session.execute(
            select(SupplementStack).where(
                SupplementStack.id == supplement_id,
                SupplementStack.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if not supp:
        raise HTTPException(status_code=404, detail="Supplement not found")

    day = target_date or date.today()
    existing = (
        await session.execute(
            select(SupplementLog).where(
                SupplementLog.user_id == user.id,
                SupplementLog.supplement_id == supplement_id,
                SupplementLog.logged_date == day,
            )
        )
    ).scalar_one_or_none()

    if existing:
        existing.taken = not existing.taken
        session.add(existing)
        taken = existing.taken
    else:
        log = SupplementLog(user_id=user.id, supplement_id=supplement_id, logged_date=day, taken=True)
        session.add(log)
        taken = True

    await session.commit()
    return {"supplement_id": str(supplement_id), "date": day.isoformat(), "taken": taken}


@router.get("/micros/radar")
async def get_micronutrient_radar(
    target_date: Optional[date] = None,
    user: User = Depends(get_current_user),
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="micros_radar")),
    session: AsyncSession = Depends(get_session),
):
    day = target_date or date.today()
    totals = {k: 0.0 for k in MICRO_KEYS}

    meals = (
        await session.execute(
            select(MealLog).where(MealLog.user_id == user.id, MealLog.logged_date == day)
        )
    ).scalars().all()
    if meals:
        meal_ids = [m.id for m in meals]
        items = (
            await session.execute(select(MealItem).where(MealItem.meal_log_id.in_(meal_ids)))
        ).scalars().all()
        for it in items:
            for k, val in it.computed_micros_json.items():
                if k in totals:
                    totals[k] += float(val)

    supp_logs = (
        await session.execute(
            select(SupplementLog).where(
                SupplementLog.user_id == user.id,
                SupplementLog.logged_date == day,
                SupplementLog.taken == True,  # noqa: E712
            )
        )
    ).scalars().all()
    if supp_logs:
        supp_ids = [sl.supplement_id for sl in supp_logs]
        supps = (
            await session.execute(
                select(SupplementStack).where(
                    SupplementStack.id.in_(supp_ids),
                    SupplementStack.user_id == user.id,
                )
            )
        ).scalars().all()
        supp_by_id = {s.id: s for s in supps}
        for sl in supp_logs:
            s = supp_by_id.get(sl.supplement_id)
            if not s:
                continue
            for k, val in s.micros_payload_json.items():
                if k in totals:
                    totals[k] += float(val)

    radar = []
    alerts = []
    for k in MICRO_KEYS:
        rda = MICRO_TARGETS[k]["rda"] or 1.0
        ul = MICRO_TARGETS[k]["ul"]
        val = round(totals[k], 2)
        pct = round((val / rda) * 100.0, 1)
        over_ul = bool(ul is not None and val > ul)
        if over_ul:
            alerts.append({"nutrient": k, "value": val, "upper_limit": ul})
        radar.append({"nutrient": k, "value": val, "rda": rda, "pct_rda": pct, "over_ul": over_ul})

    return {"date": day.isoformat(), "radar": radar, "ul_alerts": alerts}
