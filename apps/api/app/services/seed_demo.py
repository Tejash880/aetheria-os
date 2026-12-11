from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import func, select

from app.middleware.entitlements import bootstrap_reverse_trial
from app.models import (
    DailyBiometric,
    DayPreset,
    Exercise,
    ExerciseCategory,
    Food,
    MealItem,
    MealLog,
    MealSlot,
    PresetItem,
    SetType,
    SupplementLog,
    SupplementStack,
    SupplementTiming,
    TemplateExercise,
    User,
    WeightState,
    WorkoutSession,
    WorkoutSet,
    WorkoutTemplate,
)
from app.services.formulas import compute_epley_1rm, compute_food_portion, compute_strength_burn_kcal

SEED_FOODS: list[dict[str, Any]] = [
    {
        "name": "Chicken Breast (Boneless)",
        "region_tag": "global",
        "default_state": WeightState.RAW,
        "raw_to_cooked_yield": 0.75,
        "kcal_per_100g": 120.0,
        "protein_g": 22.5,
        "carbs_g": 0.0,
        "fats_g": 2.6,
        "fiber_g": 0.0,
        "magnesium_mg": 28.0,
        "zinc_mg": 1.0,
        "iron_mg": 0.7,
        "vit_b12_mcg": 0.3,
        "potassium_mg": 334.0,
        "sodium_mg": 45.0,
    },
    {
        "name": "Basmati White Rice",
        "region_tag": "indian_home",
        "default_state": WeightState.RAW,
        "raw_to_cooked_yield": 2.8,
        "kcal_per_100g": 356.0,
        "protein_g": 7.1,
        "carbs_g": 78.2,
        "fats_g": 0.7,
        "fiber_g": 1.3,
        "magnesium_mg": 25.0,
        "zinc_mg": 1.1,
        "iron_mg": 0.8,
        "potassium_mg": 115.0,
        "sodium_mg": 5.0,
    },
    {
        "name": "Low-Fat Paneer (Cottage Cheese)",
        "region_tag": "indian_home",
        "default_state": WeightState.RAW,
        "raw_to_cooked_yield": 0.92,
        "kcal_per_100g": 185.0,
        "protein_g": 21.0,
        "carbs_g": 4.2,
        "fats_g": 9.2,
        "calcium_mg": 380.0,
        "vit_b12_mcg": 0.8,
        "zinc_mg": 2.4,
        "sodium_mg": 30.0,
    },
    {
        "name": "Toor Dal Tadka (Home-Cooked)",
        "region_tag": "indian_home",
        "default_state": WeightState.COOKED,
        "raw_to_cooked_yield": 2.6,
        "kcal_per_100g": 118.0,
        "protein_g": 6.8,
        "carbs_g": 16.5,
        "fats_g": 2.8,
        "fiber_g": 4.8,
        "iron_mg": 1.9,
        "magnesium_mg": 42.0,
        "potassium_mg": 310.0,
        "sodium_mg": 240.0,
    },
    {
        "name": "Whole Wheat Phulka Roti",
        "region_tag": "indian_home",
        "default_state": WeightState.COOKED,
        "raw_to_cooked_yield": 1.25,
        "kcal_per_100g": 297.0,
        "protein_g": 9.8,
        "carbs_g": 55.4,
        "fats_g": 3.7,
        "fiber_g": 7.4,
        "iron_mg": 2.9,
        "magnesium_mg": 68.0,
        "potassium_mg": 215.0,
        "sodium_mg": 180.0,
    },
    {
        "name": "Plain Dosa (Fermented Rice-Lentil)",
        "region_tag": "indian_home",
        "default_state": WeightState.COOKED,
        "raw_to_cooked_yield": 1.4,
        "kcal_per_100g": 168.0,
        "protein_g": 3.9,
        "carbs_g": 29.0,
        "fats_g": 3.7,
        "fiber_g": 1.2,
        "iron_mg": 0.9,
        "sodium_mg": 210.0,
    },
    {
        "name": "Thick Curd / Dahi",
        "region_tag": "indian_home",
        "default_state": WeightState.COOKED,
        "raw_to_cooked_yield": 1.0,
        "kcal_per_100g": 64.0,
        "protein_g": 3.8,
        "carbs_g": 4.7,
        "fats_g": 3.2,
        "calcium_mg": 149.0,
        "vit_b12_mcg": 0.4,
        "potassium_mg": 155.0,
        "sodium_mg": 46.0,
    },
    {
        "name": "Whey Protein Isolate",
        "region_tag": "global",
        "default_state": WeightState.RAW,
        "raw_to_cooked_yield": 1.0,
        "kcal_per_100g": 378.0,
        "protein_g": 84.0,
        "carbs_g": 4.5,
        "fats_g": 1.8,
        "calcium_mg": 420.0,
        "potassium_mg": 480.0,
        "sodium_mg": 210.0,
    },
    {
        "name": "Whole Eggs",
        "region_tag": "global",
        "default_state": WeightState.RAW,
        "raw_to_cooked_yield": 0.95,
        "kcal_per_100g": 143.0,
        "protein_g": 12.6,
        "carbs_g": 0.7,
        "fats_g": 9.5,
        "vit_d3_iu": 82.0,
        "vit_b12_mcg": 1.1,
        "iron_mg": 1.8,
        "zinc_mg": 1.3,
        "omega3_epa_dha_mg": 120.0,
        "sodium_mg": 142.0,
    },
]

SEED_EXERCISES: list[dict[str, Any]] = [
    {
        "slug": "barbell-back-squat",
        "name": "Barbell Back Squat",
        "category": ExerciseCategory.COMPOUND,
        "equipment": "barbell",
        "setup_steps": [
            "Set bar across upper traps (high-bar) or rear delts (low-bar).",
            "Grip just outside shoulders, pull elbows down to lock lats.",
            "Take a 360-degree diaphragmatic brace before un-racking.",
        ],
        "execution_cues": [
            "Break simultaneously at hips and knees while keeping midfoot pressure.",
            "Descend until hip crease passes below top of knee.",
            "Drive up leading with chest and hips at the same speed.",
        ],
        "common_mistakes": [
            {"avoid": "Knees caving inward (valgus) out of the hole", "do_instead": "Push knees out over 2nd/3rd toes"},
            {"avoid": "Cutting depth above parallel", "do_instead": "Control 3-sec eccentric to full hip crease depth"},
        ],
        "tempo_prescription": "3-1-1-0",
        "breathing_cue": "Inhale & brace at top; exhale past sticking point.",
        "primary_muscles": ["quads", "glutes"],
        "secondary_muscles": ["hamstrings", "core", "lower_back"],
        "base_met": 6.0,
        "youtube_id": "ultWZbUMPL8",
        "youtube_start_sec": 30,
        "pose_config_json": {"tracked_angle": "squat_depth", "min_confidence": 0.65, "target_angle_min": 70, "target_angle_max": 95},
    },
    {
        "slug": "incline-dumbbell-press",
        "name": "Incline Dumbbell Press",
        "category": ExerciseCategory.COMPOUND,
        "equipment": "dumbbell",
        "setup_steps": [
            "Set bench to 30 degrees to bias clavicular pecs.",
            "Retract and depress scapulae into the pad; plant feet firmly.",
        ],
        "execution_cues": [
            "Lower dumbbells with elbows tucked at ~45 degrees.",
            "Pause 1 second at deep pec stretch before pressing up and slightly inward.",
        ],
        "common_mistakes": [
            {"avoid": "Flaring elbows to 90 degrees", "do_instead": "Maintain a 45-degree humerus angle"},
        ],
        "tempo_prescription": "3-1-1-0",
        "breathing_cue": "Inhale on descent; exhale forcefully on press.",
        "primary_muscles": ["chest"],
        "secondary_muscles": ["front_delts", "triceps"],
        "base_met": 5.2,
        "youtube_id": "8iPEnn-ltC8",
        "youtube_start_sec": 20,
        "pose_config_json": {"tracked_angle": "elbow_flare", "min_confidence": 0.65, "target_angle_min": 40, "target_angle_max": 58},
    },
    {
        "slug": "lat-pulldown-wide",
        "name": "Lat Pulldown (Wide Grip)",
        "category": ExerciseCategory.COMPOUND,
        "equipment": "cable",
        "setup_steps": [
            "Lock thighs firmly under knee pad with slight 15-degree torso lean.",
            "Take a thumbless grip 1.5x shoulder width.",
        ],
        "execution_cues": [
            "Initiate by depressing scapulae, then drive elbows down toward pockets.",
            "Control full overhead stretch at the top without losing ribcage stack.",
        ],
        "common_mistakes": [
            {"avoid": "Swinging torso backward using momentum", "do_instead": "Keep torso angle locked and pull with elbows"},
        ],
        "tempo_prescription": "2-1-2-1",
        "breathing_cue": "Exhale pulling to upper chest; inhale stretching up.",
        "primary_muscles": ["lats", "upper_back"],
        "secondary_muscles": ["biceps", "rear_delts"],
        "base_met": 4.8,
        "youtube_id": "CAwf7n6Luuc",
        "youtube_start_sec": 15,
        "pose_config_json": {"tracked_angle": "elbow_flare", "min_confidence": 0.65, "target_angle_min": 35, "target_angle_max": 60},
    },
    {
        "slug": "romanian-deadlift",
        "name": "Romanian Deadlift (RDL)",
        "category": ExerciseCategory.COMPOUND,
        "equipment": "barbell",
        "setup_steps": [
            "Hold bar at hip crease with neutral spine and soft 15-degree knee bend.",
            "Pack lats tightly so bar stays glued against thighs/shins.",
        ],
        "execution_cues": [
            "Push hips straight back until hamstrings reach full loaded stretch.",
            "Drive hips forward to lockout without hyperextending lumbar spine.",
        ],
        "common_mistakes": [
            {"avoid": "Rounding lower back to touch the floor", "do_instead": "Stop descent as soon as hip travel finishes"},
        ],
        "tempo_prescription": "3-1-1-0",
        "breathing_cue": "Brace at top; hold through hinge; exhale at lockout.",
        "primary_muscles": ["hamstrings", "glutes"],
        "secondary_muscles": ["lower_back", "forearms"],
        "base_met": 5.8,
        "youtube_id": "JCXUYuzwNrM",
        "youtube_start_sec": 25,
        "pose_config_json": {"tracked_angle": "back_hinge", "min_confidence": 0.65, "target_angle_min": 155, "target_angle_max": 180},
    },
]


async def seed_demo_workspace(session: AsyncSession, user: User) -> dict[str, Any]:
    """Idempotent 1-Click 'Load 14-Day Demo Workspace' seeder."""
    sub = await bootstrap_reverse_trial(session, user)

    existing_bio_count = (
        await session.execute(
            select(func.count()).select_from(DailyBiometric).where(DailyBiometric.user_id == user.id)
        )
    ).scalar_one()
    if existing_bio_count > 0:
        existing_meals = (
            await session.execute(
                select(func.count()).select_from(MealLog).where(MealLog.user_id == user.id)
            )
        ).scalar_one()
        return {
            "already_seeded": True,
            "seeded_days": existing_bio_count,
            "meals_logged": existing_meals,
            "trial_status": f"{sub.tier.value}_{sub.status.value}",
        }

    food_map: dict[str, Food] = {}
    for item in SEED_FOODS:
        existing = (await session.execute(select(Food).where(Food.name == item["name"]))).scalar_one_or_none()
        if existing is None:
            existing = Food(**item)
            session.add(existing)
            await session.flush()
        food_map[existing.name] = existing

    ex_map: dict[str, Exercise] = {}
    for ex_data in SEED_EXERCISES:
        existing = (await session.execute(select(Exercise).where(Exercise.slug == ex_data["slug"]))).scalar_one_or_none()
        if existing is None:
            existing = Exercise(**ex_data)
            session.add(existing)
            await session.flush()
        ex_map[existing.slug] = existing

    supplements_spec = [
        ("Vitamin D3 + K2", SupplementTiming.WITH_MEAL, "2000 IU / 100 mcg", {"vit_d3_iu": 2000, "vit_k2_mcg": 100}),
        ("Omega-3 EPA/DHA", SupplementTiming.WITH_MEAL, "1500 mg EPA+DHA", {"omega3_epa_dha_mg": 1500}),
        ("Creatine Monohydrate", SupplementTiming.PRE_POST_WORKOUT, "5g Daily", {}),
        ("Magnesium Glycinate", SupplementTiming.NIGHT, "320 mg Elemental", {"magnesium_mg": 320}),
        ("Zinc Picolinate", SupplementTiming.NIGHT, "15 mg", {"zinc_mg": 15}),
    ]
    supp_objs: list[SupplementStack] = []
    for name, bucket, dosage, payload in supplements_spec:
        s = SupplementStack(
            user_id=user.id,
            name=name,
            timing_bucket=bucket,
            dosage_label=dosage,
            micros_payload_json=payload,
        )
        session.add(s)
        await session.flush()
        supp_objs.append(s)

    preset = DayPreset(
        user_id=user.id,
        name="Non-Veg Training Day",
        description="High-protein 2,400 kcal raw-weighed lean chicken, basmati rice, curd & whey protocol.",
        dietary_mode="non_veg",
    )
    session.add(preset)
    await session.flush()
    session.add_all(
        [
            PresetItem(preset_id=preset.id, food_id=food_map["Whole Eggs"].id, meal_slot=MealSlot.BREAKFAST, weight_state=WeightState.RAW, quantity_g=200, sort_order=1),
            PresetItem(preset_id=preset.id, food_id=food_map["Chicken Breast (Boneless)"].id, meal_slot=MealSlot.LUNCH, weight_state=WeightState.RAW, quantity_g=250, sort_order=2),
            PresetItem(preset_id=preset.id, food_id=food_map["Basmati White Rice"].id, meal_slot=MealSlot.LUNCH, weight_state=WeightState.RAW, quantity_g=120, sort_order=3),
            PresetItem(preset_id=preset.id, food_id=food_map["Whey Protein Isolate"].id, meal_slot=MealSlot.POST_WORKOUT, weight_state=WeightState.RAW, quantity_g=40, sort_order=4),
        ]
    )

    push_tpl = WorkoutTemplate(user_id=user.id, name="Push Hypertrophy A", split_tag="push")
    session.add(push_tpl)
    await session.flush()
    session.add(
        TemplateExercise(
            template_id=push_tpl.id,
            exercise_id=ex_map["incline-dumbbell-press"].id,
            sort_order=1,
            target_sets=4,
            target_rep_range="8-10",
            default_rest_sec=120,
        )
    )

    today = date.today()
    total_meals = 0
    total_tonnage = 0.0

    for offset in range(13, -1, -1):
        d = today - timedelta(days=offset)
        is_veg_day = (offset % 7) in (2, 5)

        meal = MealLog(
            user_id=user.id,
            logged_date=d,
            meal_slot=MealSlot.LUNCH,
            title="Paneer + Dal + Roti Bowl" if is_veg_day else "Chicken + Basmati Rice + Curd",
            source="ai_nlp" if offset % 2 == 0 else "manual",
            energy_score=5 if not is_veg_day else 4,
            clarity_score=5 if offset % 3 != 0 else 4,
            digestion_score=5,
            reflection_tags=["locked_in", "clean_digestion"],
        )
        session.add(meal)
        await session.flush()
        total_meals += 1

        primary_food = food_map["Low-Fat Paneer (Cottage Cheese)"] if is_veg_day else food_map["Chicken Breast (Boneless)"]
        calc = compute_food_portion(primary_food, 250.0, WeightState.RAW)
        session.add(
            MealItem(
                meal_log_id=meal.id,
                food_id=primary_food.id,
                weight_state=WeightState.RAW,
                quantity_g=250.0,
                computed_kcal=float(calc["kcal"]),
                computed_protein_g=float(calc["protein_g"]),
                computed_carbs_g=float(calc["carbs_g"]),
                computed_fats_g=float(calc["fats_g"]),
                computed_micros_json=dict(calc["micros"]),  # type: ignore[arg-type]
            )
        )

        for s in supp_objs:
            session.add(SupplementLog(user_id=user.id, supplement_id=s.id, logged_date=d, taken=True))

        session.add(
            DailyBiometric(
                user_id=user.id,
                date=d,
                body_weight_kg=round(75.4 - offset * 0.03, 1),
                steps=8600 + (offset % 4) * 950,
                active_calories_kcal=480.0 + (offset % 3) * 90.0,
                resting_hr_bpm=56,
                sleep_hours=7.5,
                hydration_ml=3100,
                fuel_score=88 + (offset % 9),
                protein_streak_days=14 - offset,
                health_source="apple_health",
            )
        )

        if offset % 2 == 0:
            progression_step = (14 - offset) // 2
            ex_slug = ["incline-dumbbell-press", "lat-pulldown-wide", "barbell-back-squat"][progression_step % 3]
            ex = ex_map[ex_slug]
            base_w = 27.5 if ex_slug == "incline-dumbbell-press" else (65.0 if ex_slug == "lat-pulldown-wide" else 90.0)
            w = base_w + progression_step * 2.5

            ws = WorkoutSession(
                user_id=user.id,
                template_id=push_tpl.id if ex_slug == "incline-dumbbell-press" else None,
                title=f"Session — {ex.name}",
                started_at=datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=17),
                ended_at=datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc) + timedelta(hours=18),
                active_duration_min=52.0,
            )
            session.add(ws)
            await session.flush()

            session_tonnage = 0.0
            for set_idx in range(1, 5):
                reps = 10 if set_idx < 4 else 8
                set_w = w + (2.5 if set_idx == 4 else 0.0)
                est_1rm = compute_epley_1rm(set_w, reps)
                session_tonnage += set_w * reps
                session.add(
                    WorkoutSet(
                        session_id=ws.id,
                        exercise_id=ex.id,
                        set_number=set_idx,
                        set_type=SetType.WORKING,
                        weight_kg=set_w,
                        reps=reps,
                        rpe=8.5,
                        rir=1.5,
                        estimated_1rm_kg=est_1rm,
                        is_pr=(offset == 0 and set_idx == 4),
                    )
                )

            ws.total_tonnage_kg = round(session_tonnage, 1)
            ws.estimated_burn_kcal = compute_strength_burn_kcal(
                user.body_weight_kg, ex.base_met, 52.0, session_tonnage, ex.category, 8.5
            )
            ws.training_xp_awarded = 350 + (150 if offset == 0 else 0)
            total_tonnage += session_tonnage
            session.add(ws)

    await session.commit()
    return {
        "already_seeded": False,
        "seeded_days": 14,
        "foods_count": len(food_map),
        "exercises_count": len(ex_map),
        "meals_logged": total_meals,
        "total_tonnage_kg": round(total_tonnage, 1),
        "trial_status": f"{sub.tier.value}_{sub.status.value}",
    }
