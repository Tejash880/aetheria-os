import hashlib
import hmac
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, select

from app.core.config import get_settings
from app.core.database import get_session
from app.main import _RATE_BUCKETS, app
from app.models import Exercise, Food, User, WorkoutSession
from app.services.billing import MockBillingAdapter
from app.services.seed_demo import seed_demo_workspace


@pytest.fixture
async def db_session():
    _RATE_BUCKETS.clear()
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


async def test_auth_validation_and_token_verification(client: AsyncClient, db_session: AsyncSession):
    unauth = await client.get("/api/auth/me")
    assert unauth.status_code == 401
    assert unauth.headers.get("www-authenticate") == "Bearer"
    assert (await client.get("/api/nutrition/micros/radar")).status_code == 401

    short_pw = await client.post(
        "/api/auth/register",
        json={"email": "short@aetheria.app", "password": "123", "full_name": "Short"},
    )
    assert short_pw.status_code == 422

    # Multi-byte UTF-8 password exceeding bcrypt 72-byte limit must return 422, not 500
    long_utf8_pw = await client.post(
        "/api/auth/register",
        json={"email": "utf8@aetheria.app", "password": "🔥" * 20, "full_name": "Unicode"},
    )
    assert long_utf8_pw.status_code == 422

    bad_sig = jwt.encode({"sub": str(uuid4()), "iss": "aetheria-os"}, "invalid-key", algorithm="HS256")
    assert (await client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_sig}"})).status_code == 401

    settings = get_settings()
    bad_iss = jwt.encode({"sub": str(uuid4()), "iss": "other-app"}, settings.jwt_secret, algorithm="HS256")
    assert (await client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_iss}"})).status_code == 401

    r1 = await client.post(
        "/api/auth/register",
        json={"email": "User@Aetheria.App", "password": "ValidPassword123!", "full_name": "One"},
    )
    assert r1.status_code == 201
    r2 = await client.post(
        "/api/auth/register",
        json={"email": "user@aetheria.app", "password": "ValidPassword123!", "full_name": "Two"},
    )
    assert r2.status_code == 409

    # Deactivated user must not be able to log in
    user = (await db_session.execute(select(User).where(User.email == "user@aetheria.app"))).scalar_one()
    user.is_active = False
    await db_session.commit()
    inactive_login = await client.post(
        "/api/auth/login",
        json={"email": "user@aetheria.app", "password": "ValidPassword123!"},
    )
    assert inactive_login.status_code == 401


async def test_tenant_isolation_on_sessions_and_prs(client: AsyncClient, db_session: AsyncSession):
    a_reg = await client.post(
        "/api/auth/register",
        json={"email": "usera@aetheria.app", "password": "PasswordA123!", "full_name": "User A"},
    )
    b_reg = await client.post(
        "/api/auth/register",
        json={"email": "userb@aetheria.app", "password": "PasswordB123!", "full_name": "User B"},
    )
    a_headers = {"Authorization": f"Bearer {a_reg.json()['access_token']}"}
    b_headers = {"Authorization": f"Bearer {b_reg.json()['access_token']}"}

    ex = Exercise(slug="bench-press", name="Barbell Bench Press", base_met=5.5)
    db_session.add(ex)
    await db_session.flush()

    user_a = (await db_session.execute(select(User).where(User.email == "usera@aetheria.app"))).scalar_one()
    user_b = (await db_session.execute(select(User).where(User.email == "userb@aetheria.app"))).scalar_one()
    ws_a = WorkoutSession(user_id=user_a.id, title="User A Push")
    ws_b = WorkoutSession(user_id=user_b.id, title="User B Push")
    db_session.add_all([ws_a, ws_b])
    await db_session.commit()

    # Warmup set must never count as PR or poison the working-set PR baseline
    warmup_set = await client.post(
        "/api/training/sets",
        headers=a_headers,
        json={
            "session_id": str(ws_a.id),
            "exercise_id": str(ex.id),
            "set_number": 1,
            "set_type": "warmup",
            "weight_kg": 250,
            "reps": 5,
        },
    )
    assert warmup_set.status_code == 200
    assert warmup_set.json()["is_pr"] is False

    a_set = await client.post(
        "/api/training/sets",
        headers=a_headers,
        json={"session_id": str(ws_a.id), "exercise_id": str(ex.id), "set_number": 2, "weight_kg": 200, "reps": 5},
    )
    assert a_set.status_code == 200
    assert a_set.json()["is_pr"] is True

    cross_tenant = await client.post(
        "/api/training/sets",
        headers=b_headers,
        json={"session_id": str(ws_a.id), "exercise_id": str(ex.id), "set_number": 3, "weight_kg": 100, "reps": 5},
    )
    assert cross_tenant.status_code == 404

    b_set = await client.post(
        "/api/training/sets",
        headers=b_headers,
        json={"session_id": str(ws_b.id), "exercise_id": str(ex.id), "set_number": 1, "weight_kg": 80, "reps": 8},
    )
    assert b_set.status_code == 200
    assert b_set.json()["is_pr"] is True


async def test_webhook_auth_input_bounds_and_headers(client: AsyncClient, db_session: AsyncSession):
    reg = await client.post(
        "/api/auth/register",
        json={"email": "sec@aetheria.app", "password": "SecurePassword123!", "full_name": "Sec"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    me_resp = await client.get("/api/auth/me", headers=headers)
    assert me_resp.headers["X-Content-Type-Options"] == "nosniff"
    assert me_resp.headers["X-Frame-Options"] == "DENY"
    assert me_resp.headers["Cache-Control"] == "no-store"

    # MockBillingAdapter must reject invalid/missing signatures
    adapter = MockBillingAdapter()
    assert adapter.verify_webhook(b'{"event":"test"}', "") is False
    assert adapter.verify_webhook(b'{"event":"test"}', "invalid-sig") is False

    bad_rc = await client.post(
        "/api/billing/webhooks/revenuecat",
        headers={"Authorization": "Bearer wrong-token"},
        json={"event": {"type": "INITIAL_PURCHASE", "app_user_id": reg.json()["user_id"]}},
    )
    assert bad_rc.status_code == 401

    food = Food(name="Oats", kcal_per_100g=389, protein_g=16.9, carbs_g=66.3, fats_g=6.9)
    db_session.add(food)
    await db_session.commit()

    neg_qty = await client.post(
        "/api/nutrition/meals",
        headers=headers,
        json={"food_id": str(food.id), "quantity_g": -50},
    )
    assert neg_qty.status_code == 422

    long_prompt = await client.post(
        "/api/ai/parse-log",
        headers=headers,
        json={"text": "a" * 1500},
    )
    assert long_prompt.status_code == 422

    # Vegan macro solver must never recommend dairy items
    sec_user = (await db_session.execute(select(User).where(User.email == "sec@aetheria.app"))).scalar_one()
    sec_user.dietary_mode = "vegan"
    await db_session.commit()

    vegan_solve = await client.post(
        "/api/ai/macro-solver",
        headers=headers,
        json={
            "remaining_kcal": 420,
            "remaining_protein_g": 45,
            "remaining_carbs_g": 30,
            "remaining_fats_g": 12,
        },
    )
    assert vegan_solve.status_code == 200
    vegan_text = str(vegan_solve.json()).lower()
    assert "paneer" not in vegan_text
    assert "curd" not in vegan_text
    assert "whey" not in vegan_text

    # Demo seed must be idempotent across repeated invocations
    s1 = await seed_demo_workspace(db_session, sec_user)
    s2 = await seed_demo_workspace(db_session, sec_user)
    assert s1["already_seeded"] is False
    assert s2["already_seeded"] is True
    assert s1["seeded_days"] == 14
    assert s2["seeded_days"] == 14

    settings = get_settings()
    body = b'{"event":"subscription.active"}'
    sig = hmac.new(settings.web_mor_webhook_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    assert adapter.verify_webhook(body, sig) is True
