"use client";

import { create } from "zustand";
import type {
  EatBackMode,
  EntitlementState,
  ExerciseDefinition,
  FoodItem,
  LoggedMeal,
  LoggedSet,
  SupplementItem,
  WeightState,
} from "@aetheria/shared-types";
import {
  DEMO_EXERCISES,
  DEMO_FOODS,
  DEMO_MEALS_TODAY,
  DEMO_SETS_TODAY,
  DEMO_SUPPLEMENTS,
} from "@/lib/demo-data";
import { computeEpley1RM, computeFoodPortion } from "@/lib/formulas";
import { enqueueOfflineMutation } from "@/lib/db";
import { triggerHapticPulse, updateDesktopTrayStatus } from "@/lib/native";

export type BillingPreset =
  | "pro_trial_day1"
  | "pro_trial_day11"
  | "pro_trial_day13"
  | "pro_trial_expired"
  | "free"
  | "pro_monthly"
  | "pro_annual";

interface AetheriaStore {
  demoLoaded: boolean;
  unitSystem: "kg" | "lb";
  eatBackMode: EatBackMode;
  targetCalories: number;
  targetProteinG: number;
  targetCarbsG: number;
  targetFatsG: number;
  bodyWeightKg: number;
  hydrationMl: number;
  streakDays: number;
  wearableBurnKcal: number;

  foods: FoodItem[];
  meals: LoggedMeal[];
  supplements: SupplementItem[];
  exercises: ExerciseDefinition[];
  sets: LoggedSet[];

  entitlement: EntitlementState;
  milestoneModalDismissed: boolean;
  commandBarOpen: boolean;
  devBillingOpen: boolean;
  restTimerSec: number;
  restTimerActive: boolean;

  loadDemoWorkspace: () => void;
  setCommandBarOpen: (open: boolean) => void;
  setDevBillingOpen: (open: boolean) => void;
  dismissMilestoneModal: () => void;
  simulateBillingState: (preset: BillingPreset) => void;
  setEatBackMode: (mode: EatBackMode) => void;
  toggleUnitSystem: () => void;

  logFoodItem: (food: FoodItem, quantityG: number, state: WeightState, source?: LoggedMeal["source"]) => void;
  updateMealQuantity: (mealId: string, quantityG: number, state: WeightState) => void;
  rateMealTelemetry: (mealId: string, energy: number, clarity: number, digestion: number) => void;
  toggleSupplement: (id: string) => void;
  applyDayPreset: (presetName: "non_veg_training" | "veg_recovery") => void;

  addWorkoutSet: (exerciseId: string, weightKg: number, reps: number, rpe?: number) => void;
  adjustSetWeight: (setId: string, deltaKg: number) => void;
  startRestTimer: (seconds: number) => void;
  tickRestTimer: () => void;
}

export const useAetheriaStore = create<AetheriaStore>((set, get) => ({
  demoLoaded: true,
  unitSystem: "kg",
  eatBackMode: "half_50",
  targetCalories: 2400,
  targetProteinG: 165,
  targetCarbsG: 260,
  targetFatsG: 72,
  bodyWeightKg: 75.2,
  hydrationMl: 2750,
  streakDays: 14,
  wearableBurnKcal: 515,

  foods: DEMO_FOODS,
  meals: DEMO_MEALS_TODAY,
  supplements: DEMO_SUPPLEMENTS,
  exercises: DEMO_EXERCISES,
  sets: DEMO_SETS_TODAY,

  entitlement: {
    tier: "pro_trial",
    is_pro: true,
    is_trial: true,
    trial_days_remaining: 11,
    milestone_modal: null,
    max_day_presets: null,
    max_workout_templates: null,
    history_days: null,
    provider: "mock",
  },
  milestoneModalDismissed: false,
  commandBarOpen: false,
  devBillingOpen: false,
  restTimerSec: 0,
  restTimerActive: false,

  loadDemoWorkspace: () => {
    set({
      demoLoaded: true,
      meals: DEMO_MEALS_TODAY,
      supplements: DEMO_SUPPLEMENTS,
      sets: DEMO_SETS_TODAY,
      streakDays: 14,
      entitlement: {
        tier: "pro_trial",
        is_pro: true,
        is_trial: true,
        trial_days_remaining: 11,
        milestone_modal: null,
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
    });
    triggerHapticPulse("light");
  },

  setCommandBarOpen: (open) => set({ commandBarOpen: open }),
  setDevBillingOpen: (open) => set({ devBillingOpen: open }),
  dismissMilestoneModal: () => set({ milestoneModalDismissed: true }),

  simulateBillingState: (preset) => {
    const map: Record<BillingPreset, EntitlementState> = {
      pro_trial_day1: {
        tier: "pro_trial",
        is_pro: true,
        is_trial: true,
        trial_days_remaining: 14,
        milestone_modal: null,
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
      pro_trial_day11: {
        tier: "pro_trial",
        is_pro: true,
        is_trial: true,
        trial_days_remaining: 3,
        milestone_modal: "day_11",
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
      pro_trial_day13: {
        tier: "pro_trial",
        is_pro: true,
        is_trial: true,
        trial_days_remaining: 1,
        milestone_modal: "day_13",
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
      pro_trial_expired: {
        tier: "free",
        is_pro: false,
        is_trial: false,
        trial_days_remaining: 0,
        milestone_modal: null,
        max_day_presets: 1,
        max_workout_templates: 1,
        history_days: 7,
        provider: "mock",
      },
      free: {
        tier: "free",
        is_pro: false,
        is_trial: false,
        trial_days_remaining: 0,
        milestone_modal: null,
        max_day_presets: 1,
        max_workout_templates: 1,
        history_days: 7,
        provider: "mock",
      },
      pro_monthly: {
        tier: "pro",
        is_pro: true,
        is_trial: false,
        trial_days_remaining: 0,
        milestone_modal: null,
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
      pro_annual: {
        tier: "pro",
        is_pro: true,
        is_trial: false,
        trial_days_remaining: 0,
        milestone_modal: null,
        max_day_presets: null,
        max_workout_templates: null,
        history_days: null,
        provider: "mock",
      },
    };
    set({ entitlement: map[preset], milestoneModalDismissed: false });
  },

  setEatBackMode: (eatBackMode) => set({ eatBackMode }),
  toggleUnitSystem: () =>
    set((s) => ({ unitSystem: s.unitSystem === "kg" ? "lb" : "kg" })),

  logFoodItem: (food, quantityG, state, source = "manual") => {
    const calc = computeFoodPortion(food, quantityG, state);
    const meal: LoggedMeal = {
      id: `meal-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      logged_date: new Date().toISOString().slice(0, 10),
      meal_slot: "lunch",
      title: `${food.name} (${quantityG}g ${state})`,
      source,
      weight_state: state,
      quantity_g: quantityG,
      food_id: food.id,
      kcal: calc.kcal,
      protein_g: calc.protein_g,
      carbs_g: calc.carbs_g,
      fats_g: calc.fats_g,
      micros: calc.micros,
      reflection_tags: [],
    };
    set((s) => ({ meals: [meal, ...s.meals] }));
    enqueueOfflineMutation({ entity: "meal", action: "upsert", payload: meal as unknown as Record<string, unknown> });
    triggerHapticPulse("light");
  },

  updateMealQuantity: (mealId, quantityG, state) => {
    const { foods, meals } = get();
    const updated = meals.map((m) => {
      if (m.id !== mealId) return m;
      const food = foods.find((f) => f.id === m.food_id);
      if (!food) return m;
      const calc = computeFoodPortion(food, quantityG, state);
      return {
        ...m,
        quantity_g: quantityG,
        weight_state: state,
        title: `${food.name} (${quantityG}g ${state})`,
        kcal: calc.kcal,
        protein_g: calc.protein_g,
        carbs_g: calc.carbs_g,
        fats_g: calc.fats_g,
        micros: calc.micros,
      };
    });
    set({ meals: updated });
  },

  rateMealTelemetry: (mealId, energy, clarity, digestion) => {
    set((s) => ({
      meals: s.meals.map((m) =>
        m.id === mealId
          ? { ...m, energy_score: energy, clarity_score: clarity, digestion_score: digestion }
          : m
      ),
    }));
  },

  toggleSupplement: (id) => {
    set((s) => ({
      supplements: s.supplements.map((item) =>
        item.id === id ? { ...item, taken_today: !item.taken_today } : item
      ),
    }));
    triggerHapticPulse("light");
  },

  applyDayPreset: (presetName) => {
    const { foods, logFoodItem } = get();
    if (presetName === "non_veg_training") {
      const chicken = foods.find((f) => f.id === "food-chicken");
      const curd = foods.find((f) => f.id === "food-curd");
      if (chicken) logFoodItem(chicken, 250, "raw", "preset");
      if (curd) logFoodItem(curd, 200, "cooked", "preset");
    } else {
      const paneer = foods.find((f) => f.id === "food-paneer");
      const dal = foods.find((f) => f.id === "food-dal");
      if (paneer) logFoodItem(paneer, 200, "raw", "preset");
      if (dal) logFoodItem(dal, 250, "cooked", "preset");
    }
  },

  addWorkoutSet: (exerciseId, weightKg, reps, rpe = 8.5) => {
    const existing = get().sets.filter((s) => s.exercise_id === exerciseId);
    const est1rm = computeEpley1RM(weightKg, reps);
    const bestPrev = Math.max(0, ...existing.map((s) => s.estimated_1rm_kg));
    const isPr = est1rm > bestPrev && existing.length > 0;

    const newSet: LoggedSet = {
      id: `set-${Date.now()}-${Math.random().toString(36).slice(2, 5)}`,
      exercise_id: exerciseId,
      set_number: existing.length + 1,
      set_type: "working",
      weight_kg: weightKg,
      reps,
      rpe,
      rir: Number((10 - rpe).toFixed(1)),
      estimated_1rm_kg: est1rm,
      is_pr: isPr,
      completed: true,
      ghost_target: existing.at(-1)
        ? { weight_kg: existing.at(-1)!.weight_kg, reps: existing.at(-1)!.reps }
        : undefined,
    };

    set((s) => ({ sets: [...s.sets, newSet], restTimerSec: 120, restTimerActive: true }));
    enqueueOfflineMutation({ entity: "set", action: "upsert", payload: newSet as unknown as Record<string, unknown> });
    triggerHapticPulse(isPr ? "pr" : "light");
    updateDesktopTrayStatus(`PR ${est1rm}kg`, 120);
  },

  adjustSetWeight: (setId, deltaKg) => {
    set((s) => ({
      sets: s.sets.map((st) => {
        if (st.id !== setId) return st;
        const w = Math.max(0, Number((st.weight_kg + deltaKg).toFixed(2)));
        return { ...st, weight_kg: w, estimated_1rm_kg: computeEpley1RM(w, st.reps) };
      }),
    }));
  },

  startRestTimer: (seconds) => set({ restTimerSec: seconds, restTimerActive: true }),
  tickRestTimer: () => {
    const { restTimerActive, restTimerSec } = get();
    if (!restTimerActive) return;
    if (restTimerSec <= 1) {
      set({ restTimerSec: 0, restTimerActive: false });
      triggerHapticPulse("timer");
      updateDesktopTrayStatus("Rest Complete", 0);
    } else {
      set({ restTimerSec: restTimerSec - 1 });
    }
  },
}));
