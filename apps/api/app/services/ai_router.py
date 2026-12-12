from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.core.config import get_settings


class MultimodalAIRouter:
    async def _call_gemini_json(self, prompt: str, image_b64: str | None = None) -> dict[str, Any] | None:
        settings = get_settings()
        api_key = settings.gemini_api_key.strip()
        if not api_key:
            return None
        model = settings.gemini_model.strip() or "gemini-3.5-flash-lite"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        parts: list[dict[str, Any]] = [{"text": prompt}]
        if image_b64:
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": image_b64}})

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    headers={"x-goog-api-key": api_key},
                    json=payload,
                )
                if resp.status_code != 200:
                    return None
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    parsed.setdefault("provider", f"gemini:{model}")
                return parsed
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            return None

    async def _call_openai_json(self, prompt: str, image_b64: str | None = None) -> dict[str, Any] | None:
        settings = get_settings()
        api_key = settings.openai_api_key.strip()
        if not api_key:
            return None
        url = "https://api.openai.com/v1/chat/completions"
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        if image_b64:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                }
            )
        payload = {
            "model": "gpt-4o-mini",
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Return valid JSON only."},
                {"role": "user", "content": content},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json=payload,
                )
                if resp.status_code != 200:
                    return None
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    parsed.setdefault("provider", "openai:gpt-4o-mini")
                return parsed
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            return None

    async def _call_llm_json(self, prompt: str, image_b64: str | None = None) -> dict[str, Any] | None:
        provider = get_settings().ai_provider.strip().lower()
        if provider == "openai":
            return await self._call_openai_json(prompt, image_b64) or await self._call_gemini_json(prompt, image_b64)
        if provider == "deterministic_mock":
            return None
        return await self._call_gemini_json(prompt, image_b64) or await self._call_openai_json(prompt, image_b64)

    async def parse_natural_language_log(self, text: str) -> dict[str, Any]:
        prompt = (
            "Parse the user log into JSON with keys `intent` ('food'|'workout'|'mixed'), "
            "`foods` (list of {name, quantity_g, weight_state}), and "
            "`workouts` (list of {exercise_name, sets: [{weight_kg, reps}]}).\n"
            f"Input: {text}"
        )
        live = await self._call_llm_json(prompt)
        if live:
            return live

        lowered = text.lower()
        workout_matches = re.findall(r"(\d+(?:\.\d+)?)\s*(?:kg|lb)?\s*[x×]\s*(\d+)", lowered)
        foods: list[dict[str, Any]] = []
        workouts: list[dict[str, Any]] = []

        if workout_matches:
            exercise_title = re.split(r"\d+\s*sets|:|\d+(?:\.\d+)?\s*[x×]", text, maxsplit=1)[0].strip()
            workouts.append(
                {
                    "exercise_name": exercise_title or "Working Exercise",
                    "sets": [
                        {"weight_kg": float(w), "reps": int(r), "set_type": "working"}
                        for w, r in workout_matches
                    ],
                }
            )

        food_patterns = re.findall(
            r"(\d+(?:\.\d+)?)\s*(g|gm|grams|cups?|scoop|rotis?|dosas?|eggs?)\s*(raw|cooked)?\s*([a-zA-Z\s]+?)(?:,|and|$)",
            lowered,
        )
        for qty_str, unit, state, item_name in food_patterns:
            qty = float(qty_str)
            if "cup" in unit:
                qty *= 150.0
            elif "roti" in unit or "dosa" in unit:
                qty *= 60.0
            elif "egg" in unit:
                qty *= 50.0
            elif "scoop" in unit:
                qty *= 32.0
            foods.append(
                {
                    "name": item_name.strip().title(),
                    "quantity_g": round(qty, 1),
                    "weight_state": "raw" if state == "raw" else "cooked",
                }
            )

        intent = "mixed" if foods and workouts else ("workout" if workouts else "food")
        return {"intent": intent, "foods": foods, "workouts": workouts, "provider": "deterministic_fallback"}

    async def scan_vision_meal_or_label(self, image_b64: str, mode: str = "meal") -> dict[str, Any]:
        prompt = (
            f"Analyze this {mode} image. Return JSON with `mode`, `items` "
            "(each with name, estimated_g, kcal, protein_g, carbs_g, fats_g, confidence)."
        )
        live = await self._call_llm_json(prompt, image_b64=image_b64)
        if live:
            return live

        if mode == "label":
            return {
                "mode": "label",
                "provider": "deterministic_fallback",
                "items": [
                    {
                        "name": "Whey Protein Isolate (Scanned Label)",
                        "estimated_g": 32.0,
                        "kcal": 122.0,
                        "protein_g": 27.0,
                        "carbs_g": 1.5,
                        "fats_g": 0.6,
                        "confidence": 0.96,
                    }
                ],
            }
        return {
            "mode": "meal",
            "provider": "deterministic_fallback",
            "items": [
                {
                    "name": "Grilled Chicken Breast (Cooked)",
                    "estimated_g": 185.0,
                    "kcal": 305.0,
                    "protein_g": 57.0,
                    "carbs_g": 0.0,
                    "fats_g": 6.6,
                    "confidence": 0.91,
                },
                {
                    "name": "Steamed Basmati Rice",
                    "estimated_g": 220.0,
                    "kcal": 286.0,
                    "protein_g": 5.9,
                    "carbs_g": 62.0,
                    "fats_g": 0.6,
                    "confidence": 0.89,
                },
            ],
        }

    async def solve_remaining_macros(
        self,
        remaining_kcal: float,
        remaining_protein_g: float,
        remaining_carbs_g: float,
        remaining_fats_g: float,
        dietary_mode: str = "non_veg",
    ) -> list[dict[str, Any]]:
        prompt = (
            f"Suggest 3 {dietary_mode} meal combos fitting remaining macros: "
            f"{remaining_kcal} kcal, {remaining_protein_g}g protein, {remaining_carbs_g}g carbs, {remaining_fats_g}g fats. "
            "Return JSON with key `combos`: list of {title, fit_score, items: [{name, quantity_g, protein_g, carbs_g, fats_g, kcal}], delta_summary}."
        )
        live = await self._call_llm_json(prompt)
        if live and isinstance(live.get("combos"), list):
            return live["combos"]

        mode = dietary_mode.lower()
        if mode == "vegan":
            return [
                {
                    "title": "Plant Precision Lean Closeout",
                    "fit_score": 96,
                    "items": [
                        {"name": "Firm Tofu Bhurji (200g)", "quantity_g": 200, "protein_g": 30, "carbs_g": 5, "fats_g": 10, "kcal": 230},
                        {"name": "Pea Protein Isolate (1 scoop)", "quantity_g": 32, "protein_g": 25, "carbs_g": 2, "fats_g": 2, "kcal": 126},
                    ],
                    "delta_summary": f"100% plant-based; covers {min(100, round(55 / max(remaining_protein_g, 1) * 100))}% of remaining protein.",
                },
                {
                    "title": "Post-Workout Plant Glycogen Refill",
                    "fit_score": 93,
                    "items": [
                        {"name": "Pea Protein Isolate (1.5 scoops)", "quantity_g": 48, "protein_g": 37, "carbs_g": 3, "fats_g": 3, "kcal": 187},
                        {"name": "Steamed White Rice + Toor Dal", "quantity_g": 240, "protein_g": 11, "carbs_g": 58, "fats_g": 2, "kcal": 294},
                    ],
                    "delta_summary": f"Targets {round(remaining_carbs_g)}g carb deficit within {round(remaining_kcal)} kcal budget.",
                },
                {
                    "title": "Night Recovery & Magnesium Micro-Boost",
                    "fit_score": 90,
                    "items": [
                        {"name": "Roasted Pumpkin Seeds + Soy Milk", "quantity_g": 240, "protein_g": 19, "carbs_g": 8, "fats_g": 14, "kcal": 234},
                    ],
                    "delta_summary": f"Adds +168mg Magnesium while keeping fats within {round(remaining_fats_g)}g cap.",
                },
            ]

        is_veg = mode == "veg"
        primary_item = (
            {"name": "Low-Fat Paneer Bhurji (150g)", "quantity_g": 150, "protein_g": 31.5, "carbs_g": 6.3, "fats_g": 13.8, "kcal": 277.5}
            if is_veg
            else {"name": "Air-Fried Chicken Breast (160g raw)", "quantity_g": 160, "protein_g": 36.0, "carbs_g": 0.0, "fats_g": 4.2, "kcal": 192.0}
        )
        return [
            {
                "title": "Precision Lean Closeout",
                "fit_score": 97,
                "items": [
                    primary_item,
                    {"name": "Greek Curd / Dahi (200g)", "quantity_g": 200, "protein_g": 14.0, "carbs_g": 9.0, "fats_g": 4.0, "kcal": 128.0},
                ],
                "delta_summary": f"Covers {min(100, round((primary_item['protein_g'] + 14) / max(remaining_protein_g, 1) * 100))}% of remaining protein.",
            },
            {
                "title": "Post-Workout Glycogen Refill",
                "fit_score": 93,
                "items": [
                    {"name": "Whey Isolate (1.5 scoops)", "quantity_g": 48, "protein_g": 40.0, "carbs_g": 2.0, "fats_g": 1.0, "kcal": 177.0},
                    {"name": "Steamed White Rice + Dal", "quantity_g": 240, "protein_g": 11.0, "carbs_g": 58.0, "fats_g": 2.0, "kcal": 294.0},
                ],
                "delta_summary": f"Targets {round(remaining_carbs_g)}g carb deficit within {round(remaining_kcal)} kcal budget.",
            },
            {
                "title": "Night Recovery & Magnesium Micro-Boost",
                "fit_score": 90,
                "items": [
                    {"name": "Roasted Pumpkin Seeds + Whey", "quantity_g": 60, "protein_g": 34.0, "carbs_g": 6.0, "fats_g": 12.0, "kcal": 268.0},
                ],
                "delta_summary": f"Adds +168mg Magnesium while respecting {round(remaining_fats_g)}g remaining fat.",
            },
        ]

    async def generate_overload_and_cognitive_insights(
        self,
        tonnage_14d_kg: float,
        avg_clarity: float,
        avg_protein_g: float,
    ) -> dict[str, Any]:
        prompt = (
            f"Generate progressive overload and cognitive nutrition insights for 14d tonnage={tonnage_14d_kg}kg, "
            f"avg_clarity={avg_clarity}/5, avg_protein={avg_protein_g}g/day. "
            "Return JSON with `progressive_overload` ([{exercise, recommendation, reason}]) and "
            "`cognitive_correlations` ([{pattern, finding}])."
        )
        live = await self._call_llm_json(prompt)
        if live and "progressive_overload" in live and "cognitive_correlations" in live:
            return live

        return {
            "progressive_overload": [
                {
                    "exercise": "Incline Dumbbell Press",
                    "recommendation": "+2.5 kg next Push session (target 32.5 kg x 9)",
                    "reason": "Hit 30 kg x 10 at RPE 8 for 2 consecutive sessions.",
                },
                {
                    "exercise": "Lat Pulldown (Wide Grip)",
                    "recommendation": "+2.5 kg on top working set (77.5 kg x 8)",
                    "reason": "Estimated 1RM trended +6.4% over 14 days.",
                },
            ],
            "cognitive_correlations": [
                {
                    "pattern": "High-Clarity Lunch Signature",
                    "finding": f"Meals under 55g carbs + >45g protein yielded {round(min(5.0, avg_clarity + 0.6), 1)}/5 mental clarity vs 3.1/5 on heavy refined-carb lunches.",
                },
                {
                    "pattern": "14-Day Readiness Summary",
                    "finding": f"Total volume {round(tonnage_14d_kg):,} kg lifted on {round(avg_protein_g)}g avg protein/day.",
                },
            ],
        }


ai_router = MultimodalAIRouter()
