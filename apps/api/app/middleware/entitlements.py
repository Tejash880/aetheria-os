from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Literal

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import func, select

from app.core.database import get_session
from app.core.security import get_current_user
from app.models import (
    DayPreset,
    EntitlementAuditLog,
    Subscription,
    SubscriptionStatus,
    SubscriptionTier,
    User,
    WorkoutTemplate,
)

REVERSE_TRIAL_DAYS = 14


@dataclass(frozen=True)
class EffectiveEntitlement:
    tier: SubscriptionTier
    is_pro: bool
    is_trial: bool
    trial_days_remaining: int
    milestone_modal: Literal["day_11", "day_13"] | None
    max_day_presets: int | None
    max_workout_templates: int | None
    history_days: int | None


async def bootstrap_reverse_trial(session: AsyncSession, user: User) -> Subscription:
    """Idempotent Reverse Trial bootstrap: reuses existing subscription if already created."""
    existing = (
        await session.execute(select(Subscription).where(Subscription.user_id == user.id))
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    now = datetime.now(timezone.utc)
    sub = Subscription(
        user_id=user.id,
        tier=SubscriptionTier.PRO_TRIAL,
        status=SubscriptionStatus.TRIALING,
        trial_starts_at=now,
        trial_ends_at=now + timedelta(days=REVERSE_TRIAL_DAYS),
    )
    session.add(sub)
    await session.flush()

    session.add(
        EntitlementAuditLog(
            user_id=user.id,
            subscription_id=sub.id,
            event_type="trial_started",
            previous_tier=None,
            new_tier=SubscriptionTier.PRO_TRIAL.value,
            provider=sub.provider.value,
            metadata_json={"trial_days": REVERSE_TRIAL_DAYS},
        )
    )
    await session.commit()
    await session.refresh(sub)
    return sub


async def resolve_entitlement(
    session: AsyncSession, user: User
) -> tuple[Subscription, EffectiveEntitlement]:
    result = await session.execute(select(Subscription).where(Subscription.user_id == user.id))
    sub = result.scalar_one_or_none()
    if sub is None:
        sub = await bootstrap_reverse_trial(session, user)

    now = datetime.now(timezone.utc)
    trial_end = (
        sub.trial_ends_at.replace(tzinfo=timezone.utc)
        if sub.trial_ends_at.tzinfo is None
        else sub.trial_ends_at
    )

    if sub.tier == SubscriptionTier.PRO_TRIAL and now >= trial_end:
        prev = sub.tier.value
        sub.tier = SubscriptionTier.FREE
        sub.status = SubscriptionStatus.EXPIRED
        sub.updated_at = now
        session.add(sub)
        session.add(
            EntitlementAuditLog(
                user_id=user.id,
                subscription_id=sub.id,
                event_type="trial_expired_downgrade",
                previous_tier=prev,
                new_tier=SubscriptionTier.FREE.value,
                provider=sub.provider.value,
                metadata_json={"downgraded_at": now.isoformat()},
            )
        )
        await session.commit()

    is_trial = sub.tier == SubscriptionTier.PRO_TRIAL
    is_pro = sub.tier in (SubscriptionTier.PRO, SubscriptionTier.PRO_TRIAL)

    days_left = max(0, math.ceil((trial_end - now).total_seconds() / 86400)) if is_trial else 0
    elapsed_days = REVERSE_TRIAL_DAYS - days_left if is_trial else 0

    milestone: Literal["day_11", "day_13"] | None = None
    if is_trial:
        if elapsed_days >= 13 and not sub.trial_day13_modal_seen:
            milestone = "day_13"
        elif elapsed_days >= 11 and not sub.trial_day11_modal_seen:
            milestone = "day_11"

    return sub, EffectiveEntitlement(
        tier=sub.tier,
        is_pro=is_pro,
        is_trial=is_trial,
        trial_days_remaining=days_left,
        milestone_modal=milestone,
        max_day_presets=None if is_pro else 1,
        max_workout_templates=None if is_pro else 1,
        history_days=None if is_pro else 7,
    )


def require_entitlement(
    required: Literal["pro"] = "pro",
    feature_key: str | None = None,
) -> Callable:
    async def _guard(
        user: User = Depends(get_current_user),
        session: AsyncSession = Depends(get_session),
    ) -> EffectiveEntitlement:
        sub, ent = await resolve_entitlement(session, user)
        if required == "pro" and not ent.is_pro:
            session.add(
                EntitlementAuditLog(
                    user_id=user.id,
                    subscription_id=sub.id,
                    event_type="gate_denied",
                    previous_tier=ent.tier.value,
                    new_tier=ent.tier.value,
                    feature_key=feature_key,
                    metadata_json={"required": required},
                )
            )
            await session.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "ENTITLEMENT_REQUIRED",
                    "required_tier": required,
                    "current_tier": ent.tier.value,
                    "feature": feature_key,
                    "message": "Upgrade to Pro to unlock this feature. Your historical logs remain preserved.",
                },
            )
        return ent

    return _guard


async def enforce_free_quota(
    session: AsyncSession,
    user: User,
    ent: EffectiveEntitlement,
    resource: Literal["day_presets", "workout_templates"],
) -> None:
    if ent.is_pro:
        return

    model = DayPreset if resource == "day_presets" else WorkoutTemplate
    limit = ent.max_day_presets if resource == "day_presets" else ent.max_workout_templates
    count_stmt = select(func.count()).select_from(model).where(model.user_id == user.id)
    current_count = (await session.execute(count_stmt)).scalar_one()

    if limit is not None and current_count >= limit:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "QUOTA_EXCEEDED",
                "resource": resource,
                "limit": limit,
                "message": f"Free tier supports up to {limit} {resource.replace('_', ' ')}. Upgrade to Pro for unlimited templates.",
            },
        )
