import type { EatBackMode, FoodItem, MicronutrientProfile, WeightState } from "@aetheria/shared-types";

export const MICRO_META: Record<
  keyof MicronutrientProfile,
  { label: string; unit: string; rda: number; ul: number | null }
> = {
  vit_d3_iu: { label: "Vit D3", unit: "IU", rda: 2000, ul: 4000 },
  vit_k2_mcg: { label: "Vit K2", unit: "mcg", rda: 120, ul: null },
  magnesium_mg: { label: "Magnesium", unit: "mg", rda: 420, ul: 750 },
  zinc_mg: { label: "Zinc", unit: "mg", rda: 11, ul: 40 },
  iron_mg: { label: "Iron", unit: "mg", rda: 14, ul: 45 },
  vit_b12_mcg: { label: "Vit B12", unit: "mcg", rda: 2.4, ul: null },
  vit_c_mg: { label: "Vit C", unit: "mg", rda: 90, ul: 2000 },
  omega3_epa_dha_mg: { label: "Omega-3", unit: "mg", rda: 1500, ul: 5000 },
  calcium_mg: { label: "Calcium", unit: "mg", rda: 1000, ul: 2500 },
  potassium_mg: { label: "Potassium", unit: "mg", rda: 3400, ul: null },
  sodium_mg: { label: "Sodium", unit: "mg", rda: 2300, ul: 3500 },
  fiber_g: { label: "Fiber", unit: "g", rda: 35, ul: null },
};

export function snapPortionGrams(rawValue: number): number {
  if (!Number.isFinite(rawValue) || rawValue <= 0) return 0;
  const snaps = [25, 50, 75, 100, 125, 150, 200, 250, 300, 350, 400];
  for (const s of snaps) {
    if (Math.abs(rawValue - s) <= 4) return s;
  }
  return Math.round(rawValue);
}

export function computeFoodPortion(
  food: FoodItem,
  quantityG: number,
  state: WeightState
) {
  const safeQty = Number.isFinite(quantityG) && quantityG > 0 ? quantityG : 0;
  const yieldRatio = Math.max(food.raw_to_cooked_yield, 0.1);
  let effectiveBaseG = safeQty;
  if (state !== food.default_state) {
    if (food.default_state === "raw" && state === "cooked") {
      effectiveBaseG = safeQty / yieldRatio;
    } else if (food.default_state === "cooked" && state === "raw") {
      effectiveBaseG = safeQty * yieldRatio;
    }
  }
  const factor = effectiveBaseG / 100;
  const micros = {} as MicronutrientProfile;
  (Object.keys(food.micros) as (keyof MicronutrientProfile)[]).forEach((k) => {
    micros[k] = Number((food.micros[k] * factor).toFixed(2));
  });

  return {
    kcal: Number((food.kcal_per_100g * factor).toFixed(1)),
    protein_g: Number((food.protein_g * factor).toFixed(1)),
    carbs_g: Number((food.carbs_g * factor).toFixed(1)),
    fats_g: Number((food.fats_g * factor).toFixed(1)),
    micros,
  };
}

export function computeEpley1RM(weightKg: number, reps: number): number {
  if (!Number.isFinite(weightKg) || !Number.isFinite(reps) || weightKg <= 0 || reps <= 0) return 0;
  if (reps === 1) return Number(weightKg.toFixed(2));
  return Number((weightKg * (1 + reps / 30)).toFixed(2));
}

export function computeBarbellPlatesPerSide(targetWeightKg: number, barKg = 20): number[] {
  if (!Number.isFinite(targetWeightKg) || !Number.isFinite(barKg) || targetWeightKg <= barKg) {
    return [];
  }
  const perSide = Math.min((targetWeightKg - barKg) / 2, 500);
  if (perSide <= 0) return [];
  const plateSizes = [25, 20, 15, 10, 5, 2.5, 1.25];
  const result: number[] = [];
  let remaining = perSide;
  for (const plate of plateSizes) {
    while (remaining >= plate - 0.001) {
      result.push(plate);
      remaining -= plate;
    }
  }
  return result;
}

export function computeStrengthBurnKcal(
  bodyWeightKg: number,
  baseMet: number,
  activeMinutes: number,
  tonnageKg: number,
  isCompound = true,
  avgRpe = 8.0
): number {
  const safeBw = Number.isFinite(bodyWeightKg) ? Math.max(0, bodyWeightKg) : 0;
  const safeMet = Number.isFinite(baseMet) ? Math.max(0, baseMet) : 0;
  const safeMins = Number.isFinite(activeMinutes) ? Math.max(0, activeMinutes) : 0;
  const safeTonnage = Number.isFinite(tonnageKg) ? Math.max(0, tonnageKg) : 0;
  const safeRpe = Number.isFinite(avgRpe) ? Math.max(5, Math.min(10, avgRpe)) : 8.0;

  const catMult = isCompound ? 1.12 : 0.92;
  const rpeMult = 0.85 + (safeRpe - 5) * 0.06;
  const baseBurn = safeBw * (safeMet * catMult * rpeMult) * (safeMins / 60);
  const epocDensity = (safeTonnage / 1000) * 14.5;
  return Number((baseBurn + epocDensity).toFixed(1));
}

export function computeEatBackCalories(burnedKcal: number, mode: EatBackMode): number {
  const safeBurn = Number.isFinite(burnedKcal) ? Math.max(0, burnedKcal) : 0;
  if (mode === "full_100") return Number(safeBurn.toFixed(1));
  if (mode === "half_50") return Number((safeBurn * 0.5).toFixed(1));
  return 0;
}
