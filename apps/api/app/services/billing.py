from __future__ import annotations

import hashlib
import hmac
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.config import get_settings
from app.models import (
    BillingProviderType,
    EntitlementAuditLog,
    Subscription,
    SubscriptionStatus,
    SubscriptionTier,
    User,
)

settings = get_settings()


class BillingProvider(ABC):
    provider_type: BillingProviderType

    @abstractmethod
    async def create_checkout_url(self, user: User, plan: Literal["pro_monthly", "pro_annual"]) -> str:
        ...

    @abstractmethod
    async def create_portal_url(self, user: User, subscription: Subscription) -> str:
        ...

    @abstractmethod
    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        ...


class MockBillingAdapter(BillingProvider):
    provider_type = BillingProviderType.MOCK

    async def create_checkout_url(self, user: User, plan: Literal["pro_monthly", "pro_annual"]) -> str:
        qs = urlencode({"mock_checkout": "success", "plan": plan, "user": str(user.id)})
        return f"/billing?{qs}"

    async def create_portal_url(self, user: User, subscription: Subscription) -> str:
        return "/billing?mock_portal=open"

    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        secret = settings.web_mor_webhook_secret.strip()
        if not signature_header or not secret:
            return False
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature_header)

    async def simulate_state(
        self,
        session: AsyncSession,
        user: User,
        preset: Literal[
            "pro_trial_day1",
            "pro_trial_day11",
            "pro_trial_day13",
            "pro_trial_expired",
            "free",
            "pro_monthly",
            "pro_annual",
        ],
    ) -> Subscription:
        result = await session.execute(select(Subscription).where(Subscription.user_id == user.id))
        sub = result.scalar_one_or_none()
        now = datetime.now(timezone.utc)

        if sub is None:
            sub = Subscription(
                user_id=user.id,
                trial_starts_at=now,
                trial_ends_at=now + timedelta(days=14),
            )
            session.add(sub)

        prev_tier = sub.tier.value
        sub.provider = BillingProviderType.MOCK
        sub.trial_day11_modal_seen = False
        sub.trial_day13_modal_seen = False

        if preset == "pro_trial_day1":
            sub.tier = SubscriptionTier.PRO_TRIAL
            sub.status = SubscriptionStatus.TRIALING
            sub.trial_starts_at = now
            sub.trial_ends_at = now + timedelta(days=14)
        elif preset == "pro_trial_day11":
            sub.tier = SubscriptionTier.PRO_TRIAL
            sub.status = SubscriptionStatus.TRIALING
            sub.trial_starts_at = now - timedelta(days=11)
            sub.trial_ends_at = now + timedelta(days=3)
        elif preset == "pro_trial_day13":
            sub.tier = SubscriptionTier.PRO_TRIAL
            sub.status = SubscriptionStatus.TRIALING
            sub.trial_starts_at = now - timedelta(days=13)
            sub.trial_ends_at = now + timedelta(days=1)
        elif preset == "pro_trial_expired":
            sub.tier = SubscriptionTier.PRO_TRIAL
            sub.status = SubscriptionStatus.TRIALING
            sub.trial_starts_at = now - timedelta(days=15)
            sub.trial_ends_at = now - timedelta(hours=1)
        elif preset == "free":
            sub.tier = SubscriptionTier.FREE
            sub.status = SubscriptionStatus.EXPIRED
            sub.current_period_end = None
        elif preset == "pro_monthly":
            sub.tier = SubscriptionTier.PRO
            sub.status = SubscriptionStatus.ACTIVE
            sub.current_period_end = now + timedelta(days=30)
        elif preset == "pro_annual":
            sub.tier = SubscriptionTier.PRO
            sub.status = SubscriptionStatus.ACTIVE
            sub.current_period_end = now + timedelta(days=365)

        sub.updated_at = now
        session.add(sub)
        await session.flush()

        session.add(
            EntitlementAuditLog(
                user_id=user.id,
                subscription_id=sub.id,
                event_type=f"mock_override_{preset}",
                previous_tier=prev_tier,
                new_tier=sub.tier.value,
                provider=BillingProviderType.MOCK.value,
                metadata_json={"preset": preset},
            )
        )
        await session.commit()
        await session.refresh(sub)
        return sub


class WebMoRBillingAdapter(BillingProvider):
    """Unified Merchant of Record adapter for Dodo Payments, Stripe, or Razorpay."""

    def __init__(self, provider: BillingProviderType = BillingProviderType.DODO) -> None:
        self.provider_type = provider

    async def create_checkout_url(self, user: User, plan: Literal["pro_monthly", "pro_annual"]) -> str:
        base_urls = {
            BillingProviderType.DODO: "https://checkout.dodopayments.com/session",
            BillingProviderType.STRIPE: "https://checkout.stripe.com/c/pay",
            BillingProviderType.RAZORPAY: "https://pages.razorpay.com/aetheria",
        }
        base = base_urls.get(self.provider_type, "https://checkout.dodopayments.com/session")
        qs = urlencode({"client_reference_id": str(user.id), "plan": plan, "email": user.email})
        return f"{base}?{qs}"

    async def create_portal_url(self, user: User, subscription: Subscription) -> str:
        customer = subscription.provider_customer_id or str(user.id)
        return f"https://billing.aetheria.app/portal/{self.provider_type.value}/{customer}"

    def verify_webhook(self, raw_body: bytes, signature_header: str | None) -> bool:
        secret = settings.web_mor_webhook_secret.strip()
        if not signature_header or not secret:
            return False
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature_header)


async def apply_revenuecat_webhook(
    session: AsyncSession,
    payload: dict[str, Any],
) -> dict[str, Any]:
    event = payload.get("event", payload)
    event_type = str(event.get("type", "")).upper()
    app_user_id = event.get("app_user_id")
    if not app_user_id:
        raise ValueError("Missing app_user_id in RevenueCat payload")

    user_uuid = UUID(str(app_user_id))
    user_exists = (await session.execute(select(User).where(User.id == user_uuid))).scalar_one_or_none()
    if user_exists is None:
        raise ValueError("Unknown app_user_id")

    result = await session.execute(select(Subscription).where(Subscription.user_id == user_uuid))
    sub = result.scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if sub is None:
        sub = Subscription(
            user_id=user_uuid,
            trial_starts_at=now,
            trial_ends_at=now + timedelta(days=14),
        )
        session.add(sub)

    prev_tier = sub.tier.value
    sub.provider = BillingProviderType.REVENUECAT
    sub.provider_customer_id = str(app_user_id)

    exp_ms = event.get("expiration_at_ms")
    exp_dt = datetime.fromtimestamp(exp_ms / 1000, tz=timezone.utc) if exp_ms else now + timedelta(days=30)

    if event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION"):
        sub.tier = SubscriptionTier.PRO
        sub.status = SubscriptionStatus.ACTIVE
        sub.current_period_end = exp_dt
    elif event_type == "CANCELLATION":
        sub.status = SubscriptionStatus.CANCELED
    elif event_type == "EXPIRATION":
        sub.tier = SubscriptionTier.FREE
        sub.status = SubscriptionStatus.EXPIRED
        sub.current_period_end = exp_dt

    sub.updated_at = now
    session.add(sub)
    await session.flush()

    session.add(
        EntitlementAuditLog(
            user_id=user_uuid,
            subscription_id=sub.id,
            event_type=f"revenuecat_{event_type.lower()}",
            previous_tier=prev_tier,
            new_tier=sub.tier.value,
            provider=BillingProviderType.REVENUECAT.value,
            metadata_json={"event_type": event_type, "product_id": event.get("product_id")},
        )
    )
    await session.commit()
    return {"status": "processed", "user_id": str(user_uuid), "tier": sub.tier.value}


def get_billing_adapter() -> BillingProvider:
    p = settings.billing_provider.lower()
    if p == "dodo":
        return WebMoRBillingAdapter(BillingProviderType.DODO)
    if p == "stripe":
        return WebMoRBillingAdapter(BillingProviderType.STRIPE)
    if p == "razorpay":
        return WebMoRBillingAdapter(BillingProviderType.RAZORPAY)
    return MockBillingAdapter()
