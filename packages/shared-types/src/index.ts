export type SubscriptionTier = "pro_trial" | "free" | "pro";
export type BillingProviderType = "mock" | "revenuecat" | "dodo" | "razorpay" | "stripe";
export type WeightState = "raw" | "cooked";
export type EatBackMode = "off" | "half_50" | "full_100";
export type MealSlot = "breakfast" | "lunch" | "dinner" | "snack" | "pre_workout" | "post_workout";
export type SupplementTiming = "morning_fasted" | "with_meal" | "pre_post_workout" | "night";
export type SetType = "warmup" | "working" | "drop" | "failure";

export interface MicronutrientProfile {
  vit_d3_iu: number;
  vit_k2_mcg: number;
  magnesium_mg: number;
  zinc_mg: number;
  iron_mg: number;
  vit_b12_mcg: number;
  vit_c_mg: number;
  omega3_epa_dha_mg: number;
  calcium_mg: number;
  potassium_mg: number;
  sodium_mg: number;
  fiber_g: number;
}

export interface EntitlementState {
  tier: SubscriptionTier;
  is_pro: boolean;
  is_trial: boolean;
  trial_days_remaining: number;
  milestone_modal: "day_11" | "day_13" | null;
  max_day_presets: number | null;
  max_workout_templates: number | null;
  history_days: number | null;
  provider: BillingProviderType;
}

export interface FoodItem {
  id: string;
  name: string;
  brand?: string | null;
  region_tag: "global" | "indian_home" | "custom";
  default_state: WeightState;
  raw_to_cooked_yield: number;
  serving_size_g: number;
  kcal_per_100g: number;
  protein_g: number;
  carbs_g: number;
  fats_g: number;
  micros: MicronutrientProfile;
}

export interface LoggedMeal {
  id: string;
  logged_date: string;
  meal_slot: MealSlot;
  title: string;
  source: "manual" | "ai_nlp" | "ai_vision" | "preset";
  weight_state: WeightState;
  quantity_g: number;
  food_id: string;
  kcal: number;
  protein_g: number;
  carbs_g: number;
  fats_g: number;
  micros: MicronutrientProfile;
  energy_score?: number | null;
  clarity_score?: number | null;
  digestion_score?: number | null;
  reflection_tags: string[];
}

export interface SupplementItem {
  id: string;
  name: string;
  timing_bucket: SupplementTiming;
  dosage_label: string;
  micros_payload: Partial<MicronutrientProfile>;
  taken_today: boolean;
}

export interface ExerciseDefinition {
  id: string;
  slug: string;
  name: string;
  category: "compound" | "isolation" | "cardio" | "mobility";
  equipment: string;
  setup_steps: string[];
  execution_cues: string[];
  common_mistakes: { avoid: string; do_instead: string }[];
  tempo_prescription: string;
  breathing_cue: string;
  primary_muscles: string[];
  secondary_muscles: string[];
  base_met: number;
  animation_url?: string | null;
  youtube_id?: string | null;
  youtube_start_sec?: number | null;
  pose_config?: {
    tracked_angle: "squat_depth" | "elbow_flare" | "back_hinge";
    min_confidence: number;
    target_angle_min: number;
    target_angle_max: number;
  };
}

export interface LoggedSet {
  id: string;
  exercise_id: string;
  set_number: number;
  set_type: SetType;
  weight_kg: number;
  reps: number;
  rir?: number | null;
  rpe?: number | null;
  estimated_1rm_kg: number;
  is_pr: boolean;
  completed: boolean;
  ghost_target?: { weight_kg: number; reps: number };
}
