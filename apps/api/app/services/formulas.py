from __future__ import annotations

from app.models import EatBackMode, ExerciseCategory, Food, WeightState

MICRO_KEYS = (
    "vit_d3_iu",
    "vit_k2_mcg",
    "magnesium_mg",
    "zinc_mg",
    "iron_mg",
    "vit_b12_mcg",
    "vit_c_mg",
    "omega3_epa_dha_mg",
    "calcium_mg",
    "potassium_mg",
    "sodium_mg",
    "fiber_g",
)

# Daily RDA & Tolerable Upper Limit (UL) for safety alerts
MICRO_TARGETS: dict[str, dict[str, float | None]] = {
    "vit_d3_iu": {"rda": 2000.0, "ul": 4000.0},
    "vit_k2_mcg": {"rda": 120.0, "ul": None},
    "magnesium_mg": {"rda": 420.0, "ul": 750.0},
    "zinc_mg": {"rda": 11.0, "ul": 40.0},
    "iron_mg": {"rda": 14.0, "ul": 45.0},
    "vit_b12_mcg": {"rda": 2.4, "ul": None},
    "vit_c_mg": {"rda": 90.0, "ul": 2000.0},
    "omega3_epa_dha_mg": {"rda": 1500.0, "ul": 5000.0},
    "calcium_mg": {"rda": 1000.0, "ul": 2500.0},
    "potassium_mg": {"rda": 3400.0, "ul": None},
    "sodium_mg": {"rda": 2300.0, "ul": 3500.0},
    "fiber_g": {"rda": 35.0, "ul": None},
}


def compute_food_portion(
    food: Food,
    quantity_g: float,
    weight_state: WeightState,
) -> dict[str, float | dict[str, float]]:
    """
    Converts raw vs cooked weight using raw_to_cooked_yield.
    Example: Chicken breast (default=raw, yield=0.75):
      - 150g cooked -> equivalent to 150 / 0.75 = 200g raw nutrients.
    Example: White rice (default=raw, yield=2.8):
      - 280g cooked -> equivalent to 280 / 2.8 = 100g raw nutrients.
    """
    yield_ratio = max(food.raw_to_cooked_yield, 0.1)
    effective_base_g = quantity_g

    if weight_state != food.default_state:
        if food.default_state == WeightState.RAW and weight_state == WeightState.COOKED:
            effective_base_g = quantity_g / yield_ratio
        elif food.default_state == WeightState.COOKED and weight_state == WeightState.RAW:
            effective_base_g = quantity_g * yield_ratio

    factor = effective_base_g / 100.0
    micros = {k: round(float(getattr(food, k, 0.0)) * factor, 2) for k in MICRO_KEYS}

    return {
        "kcal": round(food.kcal_per_100g * factor, 1),
        "protein_g": round(food.protein_g * factor, 1),
        "carbs_g": round(food.carbs_g * factor, 1),
        "fats_g": round(food.fats_g * factor, 1),
        "micros": micros,
    }


def compute_epley_1rm(weight_kg: float, reps: int) -> float:
    if reps <= 0 or weight_kg <= 0:
        return 0.0
    if reps == 1:
        return round(weight_kg, 2)
    return round(weight_kg * (1.0 + reps / 30.0), 2)


def compute_strength_burn_kcal(
    body_weight_kg: float,
    base_met: float,
    active_duration_min: float,
    tonnage_kg: float,
    category: ExerciseCategory = ExerciseCategory.COMPOUND,
    avg_rpe: float = 8.0,
) -> float:
    """
    Strength Burn Formula:
    Body Weight (kg) * Exercise MET (scaled by compound/isolation & RPE) * Active Time (hr)
    + Tonnage/EPOC Density Factor
    """
    cat_mult = 1.12 if category == ExerciseCategory.COMPOUND else 0.92
    rpe_mult = 0.85 + (max(5.0, min(10.0, avg_rpe)) - 5.0) * 0.06
    scaled_met = base_met * cat_mult * rpe_mult
    active_hr = max(active_duration_min, 0.0) / 60.0
    base_burn = body_weight_kg * scaled_met * active_hr
    epoc_density = (tonnage_kg / 1000.0) * 14.5
    return round(base_burn + epoc_density, 1)


def compute_eat_back_bonus(burned_kcal: float, mode: EatBackMode) -> float:
    if mode == EatBackMode.FULL_100:
        return round(burned_kcal, 1)
    if mode == EatBackMode.HALF_50:
        return round(burned_kcal * 0.5, 1)
    return 0.0


def compute_daily_fuel_score(
    consumed_kcal: float,
    target_kcal: float,
    consumed_protein_g: float,
    target_protein_g: float,
    micros_rda_pct_avg: float,
    hydration_ml: int,
) -> int:
    protein_score = min(1.0, consumed_protein_g / max(target_protein_g, 1.0)) * 45.0
    kcal_diff_ratio = abs(consumed_kcal - target_kcal) / max(target_kcal, 1.0)
    kcal_score = max(0.0, 1.0 - kcal_diff_ratio * 1.6) * 30.0
    micro_score = min(1.0, micros_rda_pct_avg / 100.0) * 15.0
    hydration_score = min(1.0, hydration_ml / 3000.0) * 10.0
    return int(round(min(100.0, protein_score + kcal_score + micro_score + hydration_score)))
