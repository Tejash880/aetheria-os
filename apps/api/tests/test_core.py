import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, select

from app.core.config import get_settings
from app.core.database import get_session
from app.main import app
from app.middleware.entitlements import enforce_free_quota, resolve_entitlement
from app.models import (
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


@pytest.fixture
async def client(db_session: AsyncSession):
    async def _override_session():
        yield db_session

    app.dependency_overrides[get_session] = _override_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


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
    cooked = compute_food_portion(chicken, 150.0, WeightState.COOKED)
    assert cooked["kcal"] == 240.0
    assert cooked["protein_g"] == 45.0

    assert compute_epley_1rm(100.0, 10) == 133.33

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

    _, ent = await resolve_entitlement(db_session, user)
    assert ent.tier == SubscriptionTier.PRO_TRIAL
    assert ent.is_pro is True
    assert ent.trial_days_remaining == 14

    mock = MockBillingAdapter()
    await mock.simulate_state(db_session, user, "pro_trial_expired")
    _, expired_ent = await resolve_entitlement(db_session, user)
    assert expired_ent.tier == SubscriptionTier.FREE
    assert expired_ent.is_pro is False

    meals = (await db_session.execute(select(MealLog).where(MealLog.user_id == user.id))).scalars().all()
    assert len(meals) == 14

    with pytest.raises(Exception) as exc:
        await enforce_free_quota(db_session, user, expired_ent, "day_presets")
    assert "QUOTA_EXCEEDED" in str(exc.value)


async def test_full_api_end_to_end_flows(client: AsyncClient):
    # 1. Health check
    health = await client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Register -> immediate 14-day Reverse Trial
    reg = await client.post(
        "/api/auth/register",
        json={"email": "founder@aetheria.app", "password": "StrongPassword123!", "full_name": "Founder"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user_id"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Login works with bcrypt
    login = await client.post(
        "/api/auth/login",
        json={"email": "founder@aetheria.app", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert login.json()["tier"] == "pro_trial"

    # 4. 1-Click 14-Day Demo Seed (idempotent with existing trial subscription)
    seed = await client.post("/api/auth/seed-demo", headers=headers)
    assert seed.status_code == 200
    assert seed.json()["seeded_days"] == 14

    # 5. Pro endpoints succeed during Reverse Trial
    radar = await client.get("/api/nutrition/micros/radar", headers=headers)
    assert radar.status_code == 200
    assert len(radar.json()["radar"]) == 12

    nlp = await client.post(
        "/api/ai/parse-log",
        headers=headers,
        json={"text": "Lat pulldown 4 sets: 65x12, 70x10, 75x8, 75x8"},
    )
    assert nlp.status_code == 200
    assert nlp.json()["intent"] == "workout"
    assert len(nlp.json()["workouts"][0]["sets"]) == 4

    solver = await client.post(
        "/api/ai/macro-solver",
        headers=headers,
        json={"remaining_kcal": 450, "remaining_protein_g": 45, "remaining_carbs_g": 40, "remaining_fats_g": 10},
    )
    assert solver.status_code == 200
    assert len(solver.json()["combos"]) == 3

    # 6. Simulate Day-15 Trial Expiration -> Pro endpoints return 403 ENTITLEMENT_REQUIRED
    sim = await client.post(
        "/api/billing/dev/simulate",
        headers=headers,
        json={"preset": "pro_trial_expired"},
    )
    assert sim.status_code == 200
    assert sim.json()["tier"] == "free"

    denied_radar = await client.get("/api/nutrition/micros/radar", headers=headers)
    assert denied_radar.status_code == 403
    assert denied_radar.json()["detail"]["code"] == "ENTITLEMENT_REQUIRED"

    denied_ai = await client.post("/api/ai/parse-log", headers=headers, json={"text": "200g chicken"})
    assert denied_ai.status_code == 403

    # 7. RevenueCat webhook restores Pro entitlement seamlessly
    settings = get_settings()
    rc = await client.post(
        "/api/billing/webhooks/revenuecat",
        headers={"Authorization": f"Bearer {settings.revenuecat_webhook_auth}"},
        json={"event": {"type": "INITIAL_PURCHASE", "app_user_id": user_id, "product_id": "aetheria_pro_annual"}},
    )
    assert rc.status_code == 200
    assert rc.json()["tier"] == "pro"

    restored_radar = await client.get("/api/nutrition/micros/radar", headers=headers)
    assert restored_radar.status_code == 200
