import hmac
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import get_current_user
from app.middleware.entitlements import resolve_entitlement
from app.models import User
from app.services.billing import MockBillingAdapter, apply_revenuecat_webhook, get_billing_adapter

router = APIRouter(prefix="/api/billing", tags=["billing"])

_DEV_ENVIRONMENTS = {"development", "test", "local"}


class CheckoutRequest(BaseModel):
    plan: Literal["pro_monthly", "pro_annual"] = "pro_monthly"


class MockSimulateRequest(BaseModel):
    preset: Literal[
        "pro_trial_day1",
        "pro_trial_day11",
        "pro_trial_day13",
        "pro_trial_expired",
        "free",
        "pro_monthly",
        "pro_annual",
    ]


@router.get("/status")
async def billing_status(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    sub, ent = await resolve_entitlement(session, user)
    return {
        "tier": ent.tier.value,
        "status": sub.status.value,
        "provider": sub.provider.value,
        "is_pro": ent.is_pro,
        "is_trial": ent.is_trial,
        "trial_days_remaining": ent.trial_days_remaining,
        "milestone_modal": ent.milestone_modal,
        "current_period_end": sub.current_period_end.isoformat() if sub.current_period_end else None,
    }


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutRequest,
    user: User = Depends(get_current_user),
):
    adapter = get_billing_adapter()
    url = await adapter.create_checkout_url(user, payload.plan)
    return {"checkout_url": url, "provider": adapter.provider_type.value}


@router.post("/dev/simulate")
async def simulate_dev_billing(
    payload: MockSimulateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    # Fail-closed: only allowed in explicit dev/test/local environments
    current = get_settings()
    if current.environment.lower() not in _DEV_ENVIRONMENTS:
        raise HTTPException(status_code=404, detail="Not found")
    mock = MockBillingAdapter()
    sub = await mock.simulate_state(session, user, payload.preset)
    _, ent = await resolve_entitlement(session, user)
    return {
        "preset": payload.preset,
        "tier": ent.tier.value,
        "trial_days_remaining": ent.trial_days_remaining,
        "milestone_modal": ent.milestone_modal,
        "status": sub.status.value,
    }


@router.post("/webhooks/revenuecat")
async def revenuecat_webhook(
    payload: dict[str, Any],
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
):
    current = get_settings()
    rc_auth = current.revenuecat_webhook_auth.strip()
    expected = f"Bearer {rc_auth}"
    if not authorization or not rc_auth or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid RevenueCat webhook authorization")
    try:
        return await apply_revenuecat_webhook(session, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/webhooks/web-mor")
async def web_mor_webhook(
    request: Request,
    x_signature: str | None = Header(default=None),
):
    raw_body = await request.body()
    adapter = get_billing_adapter()
    if not adapter.verify_webhook(raw_body, x_signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    return {"status": "verified", "provider": adapter.provider_type.value}
