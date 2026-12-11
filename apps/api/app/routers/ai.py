from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from app.core.security import get_current_user
from app.middleware.entitlements import EffectiveEntitlement, require_entitlement
from app.models import User
from app.services.ai_router import ai_router

router = APIRouter(prefix="/api/ai", tags=["ai"])


class NLPParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Input text cannot be blank")
        return cleaned


class VisionScanRequest(BaseModel):
    image_base64: str = Field(min_length=16, max_length=8_000_000)
    mode: Literal["meal", "label"] = "meal"


class MacroSolverRequest(BaseModel):
    remaining_kcal: float = Field(ge=0.0, le=10000.0)
    remaining_protein_g: float = Field(ge=0.0, le=500.0)
    remaining_carbs_g: float = Field(ge=0.0, le=1500.0)
    remaining_fats_g: float = Field(ge=0.0, le=500.0)


@router.post("/parse-log")
async def parse_universal_log(
    payload: NLPParseRequest,
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="ai_nlp_logger")),
):
    return await ai_router.parse_natural_language_log(payload.text)


@router.post("/vision-scan")
async def vision_scan(
    payload: VisionScanRequest,
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="ai_vision_scanner")),
):
    return await ai_router.scan_vision_meal_or_label(payload.image_base64, mode=payload.mode)


@router.post("/macro-solver")
async def macro_solver(
    payload: MacroSolverRequest,
    user: User = Depends(get_current_user),
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="smart_macro_solver")),
):
    combos = await ai_router.solve_remaining_macros(
        payload.remaining_kcal,
        payload.remaining_protein_g,
        payload.remaining_carbs_g,
        payload.remaining_fats_g,
        dietary_mode=user.dietary_mode,
    )
    return {"combos": combos}


@router.get("/coach/insights")
async def coach_insights(
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="ai_cognitive_coach")),
):
    return await ai_router.generate_overload_and_cognitive_insights(
        tonnage_14d_kg=18400.0,
        avg_clarity=4.3,
        avg_protein_g=162.0,
    )
