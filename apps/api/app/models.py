from __future__ import annotations

import datetime as dt
import enum
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import JSON, Column, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def jsonb_column() -> Column:
    """Native JSONB on PostgreSQL, standard JSON fallback on SQLite for local tests."""
    return Column(JSON().with_variant(JSONB(), "postgresql"), nullable=False)


class SubscriptionTier(str, enum.Enum):
    PRO_TRIAL = "pro_trial"
    FREE = "free"
    PRO = "pro"


class BillingProviderType(str, enum.Enum):
    MOCK = "mock"
    REVENUECAT = "revenuecat"
    DODO = "dodo"
    RAZORPAY = "razorpay"
    STRIPE = "stripe"


class SubscriptionStatus(str, enum.Enum):
    TRIALING = "trialing"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    EXPIRED = "expired"


class WeightState(str, enum.Enum):
    RAW = "raw"
    COOKED = "cooked"


class EatBackMode(str, enum.Enum):
    OFF = "off"
    HALF_50 = "half_50"
    FULL_100 = "full_100"


class MealSlot(str, enum.Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"
    PRE_WORKOUT = "pre_workout"
    POST_WORKOUT = "post_workout"


class SupplementTiming(str, enum.Enum):
    MORNING_FASTED = "morning_fasted"
    WITH_MEAL = "with_meal"
    PRE_POST_WORKOUT = "pre_post_workout"
    NIGHT = "night"


class SetType(str, enum.Enum):
    WARMUP = "warmup"
    WORKING = "working"
    DROP = "drop"
    FAILURE = "failure"


class ExerciseCategory(str, enum.Enum):
    COMPOUND = "compound"
    ISOLATION = "isolation"
    CARDIO = "cardio"
    MOBILITY = "mobility"


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)
    hashed_password: Optional[str] = Field(default=None)
    full_name: str = Field(max_length=120)
    oauth_provider: Optional[str] = Field(default=None, max_length=32)
    oauth_sub: Optional[str] = Field(default=None, index=True)

    unit_system: str = Field(default="metric", max_length=16)
    dietary_mode: str = Field(default="non_veg", max_length=32)
    eat_back_mode: EatBackMode = Field(default=EatBackMode.OFF)
    body_weight_kg: float = Field(default=75.0)
    target_calories: int = Field(default=2400)
    target_protein_g: float = Field(default=160.0)
    target_carbs_g: float = Field(default=260.0)
    target_fats_g: float = Field(default=75.0)

    is_active: bool = Field(default=True)
    created_at: dt.datetime = Field(default_factory=utc_now)
    updated_at: dt.datetime = Field(default_factory=utc_now)


class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", unique=True, index=True)

    tier: SubscriptionTier = Field(default=SubscriptionTier.PRO_TRIAL, index=True)
    trial_starts_at: dt.datetime = Field(default_factory=utc_now)
    trial_ends_at: dt.datetime = Field(index=True)

    provider: BillingProviderType = Field(default=BillingProviderType.MOCK)
    provider_customer_id: Optional[str] = Field(default=None, index=True)
    provider_subscription_id: Optional[str] = Field(default=None, index=True)
    status: SubscriptionStatus = Field(default=SubscriptionStatus.TRIALING)
    current_period_end: Optional[dt.datetime] = Field(default=None)

    trial_day11_modal_seen: bool = Field(default=False)
    trial_day13_modal_seen: bool = Field(default=False)

    created_at: dt.datetime = Field(default_factory=utc_now)
    updated_at: dt.datetime = Field(default_factory=utc_now)


class EntitlementAuditLog(SQLModel, table=True):
    __tablename__ = "entitlement_audit_logs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    subscription_id: Optional[UUID] = Field(default=None, foreign_key="subscriptions.id")
    event_type: str = Field(index=True, max_length=64)
    previous_tier: Optional[str] = Field(default=None, max_length=32)
    new_tier: Optional[str] = Field(default=None, max_length=32)
    provider: Optional[str] = Field(default=None, max_length=32)
    feature_key: Optional[str] = Field(default=None, max_length=64)
    metadata_json: dict[str, Any] = Field(default_factory=dict, sa_column=jsonb_column())
    created_at: dt.datetime = Field(default_factory=utc_now, index=True)


class Food(SQLModel, table=True):
    __tablename__ = "foods"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    created_by_user_id: Optional[UUID] = Field(default=None, foreign_key="users.id", index=True)
    name: str = Field(index=True, max_length=180)
    brand: Optional[str] = Field(default=None, max_length=120)
    region_tag: str = Field(default="global", index=True, max_length=32)

    default_state: WeightState = Field(default=WeightState.RAW)
    raw_to_cooked_yield: float = Field(default=1.0)
    serving_size_g: float = Field(default=100.0)

    is_custom_recipe: bool = Field(default=False)
    recipe_ingredients_json: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=jsonb_column()
    )

    kcal_per_100g: float
    protein_g: float
    carbs_g: float
    fats_g: float
    fiber_g: float = Field(default=0.0)

    vit_d3_iu: float = Field(default=0.0)
    vit_k2_mcg: float = Field(default=0.0)
    magnesium_mg: float = Field(default=0.0)
    zinc_mg: float = Field(default=0.0)
    iron_mg: float = Field(default=0.0)
    vit_b12_mcg: float = Field(default=0.0)
    vit_c_mg: float = Field(default=0.0)
    omega3_epa_dha_mg: float = Field(default=0.0)
    calcium_mg: float = Field(default=0.0)
    potassium_mg: float = Field(default=0.0)
    sodium_mg: float = Field(default=0.0)

    created_at: dt.datetime = Field(default_factory=utc_now)


class MealLog(SQLModel, table=True):
    __tablename__ = "meals_log"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    logged_date: dt.date = Field(index=True)
    logged_at: dt.datetime = Field(default_factory=utc_now)
    meal_slot: MealSlot = Field(default=MealSlot.LUNCH)
    title: str = Field(max_length=160)
    source: str = Field(default="manual", max_length=32)

    energy_score: Optional[int] = Field(default=None, ge=1, le=5)
    clarity_score: Optional[int] = Field(default=None, ge=1, le=5)
    digestion_score: Optional[int] = Field(default=None, ge=1, le=5)
    reflection_tags: list[str] = Field(default_factory=list, sa_column=jsonb_column())
    notes: Optional[str] = Field(default=None)
    synced_at: Optional[dt.datetime] = Field(default=None)


class MealItem(SQLModel, table=True):
    __tablename__ = "meal_items"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    meal_log_id: UUID = Field(foreign_key="meals_log.id", index=True)
    food_id: UUID = Field(foreign_key="foods.id", index=True)
    weight_state: WeightState = Field(default=WeightState.RAW)
    quantity_g: float

    computed_kcal: float
    computed_protein_g: float
    computed_carbs_g: float
    computed_fats_g: float
    computed_micros_json: dict[str, float] = Field(default_factory=dict, sa_column=jsonb_column())


class DayPreset(SQLModel, table=True):
    __tablename__ = "day_presets"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    name: str = Field(max_length=120)
    description: Optional[str] = Field(default=None, max_length=255)
    dietary_mode: str = Field(default="non_veg", max_length=32)
    created_at: dt.datetime = Field(default_factory=utc_now)


class PresetItem(SQLModel, table=True):
    __tablename__ = "preset_items"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    preset_id: UUID = Field(foreign_key="day_presets.id", index=True)
    food_id: UUID = Field(foreign_key="foods.id")
    meal_slot: MealSlot = Field(default=MealSlot.LUNCH)
    weight_state: WeightState = Field(default=WeightState.RAW)
    quantity_g: float
    sort_order: int = Field(default=0)


class SupplementStack(SQLModel, table=True):
    __tablename__ = "supplement_stack"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    name: str = Field(max_length=120)
    brand: Optional[str] = Field(default=None, max_length=120)
    timing_bucket: SupplementTiming = Field(default=SupplementTiming.MORNING_FASTED)
    dosage_label: str = Field(max_length=64)
    micros_payload_json: dict[str, float] = Field(default_factory=dict, sa_column=jsonb_column())
    is_active: bool = Field(default=True)


class SupplementLog(SQLModel, table=True):
    __tablename__ = "supplement_logs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    supplement_id: UUID = Field(foreign_key="supplement_stack.id", index=True)
    logged_date: dt.date = Field(index=True)
    taken: bool = Field(default=True)
    taken_at: dt.datetime = Field(default_factory=utc_now)


class DailyBiometric(SQLModel, table=True):
    __tablename__ = "daily_biometrics"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_biometrics_user_date"),)

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    date: dt.date = Field(index=True)
    body_weight_kg: Optional[float] = Field(default=None)
    steps: int = Field(default=0)
    active_calories_kcal: float = Field(default=0.0)
    resting_hr_bpm: Optional[int] = Field(default=None)
    sleep_hours: Optional[float] = Field(default=None)
    hydration_ml: int = Field(default=0)
    fuel_score: int = Field(default=0, ge=0, le=100)
    protein_streak_days: int = Field(default=0)
    health_source: str = Field(default="manual", max_length=32)


class Exercise(SQLModel, table=True):
    __tablename__ = "exercises"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    slug: str = Field(unique=True, index=True, max_length=120)
    name: str = Field(index=True, max_length=160)
    category: ExerciseCategory = Field(default=ExerciseCategory.COMPOUND)
    equipment: str = Field(default="barbell", max_length=64)

    setup_steps: list[str] = Field(default_factory=list, sa_column=jsonb_column())
    execution_cues: list[str] = Field(default_factory=list, sa_column=jsonb_column())
    common_mistakes: list[dict[str, str]] = Field(default_factory=list, sa_column=jsonb_column())
    tempo_prescription: str = Field(default="3-1-1-0", max_length=32)
    breathing_cue: Optional[str] = Field(default=None, max_length=255)

    primary_muscles: list[str] = Field(default_factory=list, sa_column=jsonb_column())
    secondary_muscles: list[str] = Field(default_factory=list, sa_column=jsonb_column())
    base_met: float = Field(default=5.0)

    animation_url: Optional[str] = Field(default=None)
    youtube_id: Optional[str] = Field(default=None, max_length=32)
    youtube_start_sec: Optional[int] = Field(default=None)
    pose_config_json: dict[str, Any] = Field(default_factory=dict, sa_column=jsonb_column())


class WorkoutTemplate(SQLModel, table=True):
    __tablename__ = "workout_templates"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    name: str = Field(max_length=120)
    split_tag: str = Field(default="custom", max_length=32)
    notes: Optional[str] = Field(default=None)
    created_at: dt.datetime = Field(default_factory=utc_now)


class TemplateExercise(SQLModel, table=True):
    __tablename__ = "template_exercises"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    template_id: UUID = Field(foreign_key="workout_templates.id", index=True)
    exercise_id: UUID = Field(foreign_key="exercises.id")
    sort_order: int = Field(default=0)
    target_sets: int = Field(default=3)
    target_rep_range: str = Field(default="8-12", max_length=24)
    default_rest_sec: int = Field(default=120)


class WorkoutSession(SQLModel, table=True):
    __tablename__ = "workout_sessions"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    template_id: Optional[UUID] = Field(default=None, foreign_key="workout_templates.id")
    title: str = Field(max_length=160)
    started_at: dt.datetime = Field(default_factory=utc_now, index=True)
    ended_at: Optional[dt.datetime] = Field(default=None)
    active_duration_min: float = Field(default=0.0)
    total_tonnage_kg: float = Field(default=0.0)
    estimated_burn_kcal: float = Field(default=0.0)
    training_xp_awarded: int = Field(default=0)
    notes: Optional[str] = Field(default=None)


class WorkoutSet(SQLModel, table=True):
    __tablename__ = "workout_sets"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    session_id: UUID = Field(foreign_key="workout_sessions.id", index=True)
    exercise_id: UUID = Field(foreign_key="exercises.id", index=True)
    set_number: int
    set_type: SetType = Field(default=SetType.WORKING)
    weight_kg: float
    reps: int
    rir: Optional[float] = Field(default=None)
    rpe: Optional[float] = Field(default=None)
    estimated_1rm_kg: float = Field(default=0.0)
    is_pr: bool = Field(default=False)
    completed_at: dt.datetime = Field(default_factory=utc_now)


class CardioLog(SQLModel, table=True):
    __tablename__ = "cardio_logs"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="users.id", index=True)
    logged_date: dt.date = Field(index=True)
    activity_type: str = Field(max_length=64)
    duration_min: float
    distance_km: Optional[float] = Field(default=None)
    avg_hr_bpm: Optional[int] = Field(default=None)
    calories_burned_kcal: float
    source: str = Field(default="manual", max_length=32)
