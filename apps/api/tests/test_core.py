from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, select

from app.middleware.entitlements import bootstrap_reverse_trial, enforce_free_quota, resolve_entitlement
from app.models import (
    DayPreset,
    EatBackMode,
    ExerciseCategory,
    Food,
    MealLog,
    SubscriptionTier,
    User,
    WeightState,
)
from app.services.billing import MockBillingAdapter
from app.services.formulas import (
    compute_eat_back_bonus,
    compute_epley_1rm,
    compute_food_portion,
    compute_strength_burn_kcal,
)
from app.services.seed_demo import seed_demo_workspace


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


def test_raw_vs_cooked_yield_and_training_formulas():
    chicken = Food(
        name="Chicken Breast",
        default_state=WeightState.RAW,
        raw_to_cooked_yield=0.75,
        kcal_per_100g=120.0,
        protein_g=22.5,
        carbs_g=0.0,
        fats_g=2.6,
    )
    # 150g cooked chicken == 200g raw chicken
    cooked = compute_food_portion(chicken, 150.0, WeightState.COOKED)
    assert cooked["kcal"] == 240.0
    assert cooked["protein_g"] == 45.0

    # Epley 1RM: 100 * (1 + 10/30) = 133.33
    assert compute_epley_1rm(100.0, 10) == 133.33

    # Strength burn + eat-back
    burn = compute_strength_burn_kcal(75.0, 6.0, 60.0, 10000.0, ExerciseCategory.COMPOUND, 8.5)
    assert burn > 500.0
    assert compute_eat_back_bonus(burn, EatBackMode.HALF_50) == round(burn * 0.5, 1)


async def test_reverse_trial_lifecycle_and_zero_data_loss(db_session: AsyncSession):
    user = User(email="athlete@aetheria.app", full_name="Demo Athlete")
    db_session.add(user)
    await db_session.commit()

    seed_summary = await seed_demo_workspace(db_session, user)
    assert seed_summary["seeded_days"] == 14
    assert seed_summary["meals_logged"] == 14

    sub, ent = await resolve_entitlement(db_session, user)
    assert ent.tier == SubscriptionTier.PRO_TRIAL
    assert ent.is_pro is True
    assert ent.trial_days_remaining == 14

    # Simulate Day-15 expiration via Mock Billing Simulator
    mock = MockBillingAdapter()
    await mock.simulate_state(db_session, user, "pro_trial_expired")
    _, expired_ent = await resolve_entitlement(db_session, user)
    assert expired_ent.tier == SubscriptionTier.FREE
    assert expired_ent.is_pro is False

    # Verify historical Pro data is NEVER deleted on downgrade
    meals = (await db_session.execute(select(MealLog).where(MealLog.user_id == user.id))).scalars().all()
    assert len(meals) == 14

    # Free tier quota enforcement (1 Day Preset already seeded -> 2nd must raise 403)
    with pytest.raises(Exception) as exc:
        await enforce_free_quota(db_session, user, expired_ent, "day_presets")
    assert "QUOTA_EXCEEDED" in str(exc.value)
