from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import get_settings
from app.models import Exercise

# In-memory cache for resolved ExerciseDB / Wger assets
_MEDIA_CACHE: dict[str, dict[str, Any]] = {}


def resolve_exercise_media(exercise: Exercise) -> dict[str, Any]:
    """
    Layer 3 Media & Video Fallback Pipeline (sync fast path):
    1. Cached or stored Exercise Animation URL (ExerciseDB / Wger).
    2. Curated YouTube form clip embed with timestamped chapters.
    3. Zero-cost SVG biomechanics fallback.
    """
    if exercise.slug in _MEDIA_CACHE:
        return _MEDIA_CACHE[exercise.slug]

    youtube_embed = (
        f"https://www.youtube.com/embed/{exercise.youtube_id}?start={exercise.youtube_start_sec or 0}&rel=0"
        if exercise.youtube_id
        else None
    )

    resolved = {
        "slug": exercise.slug,
        "animation_url": exercise.animation_url,
        "youtube_embed_url": youtube_embed,
        "fallback_mode": "animation" if exercise.animation_url else ("youtube" if youtube_embed else "svg_biomechanics"),
        "svg_rig": {
            "primary_muscles": exercise.primary_muscles,
            "secondary_muscles": exercise.secondary_muscles,
            "tempo": exercise.tempo_prescription,
        },
    }
    _MEDIA_CACHE[exercise.slug] = resolved
    return resolved


async def fetch_exercise_media_live(exercise: Exercise) -> dict[str, Any]:
    """
    Live Layer 3 media resolver:
    1. ExerciseDB RapidAPI (when EXERCISEDB_API_KEY is configured).
    2. Free zero-key Wger Workout Manager public API (wger.de).
    3. YouTube form clip / SVG biomechanics fallback.
    """
    base = dict(resolve_exercise_media(exercise))
    if base.get("animation_url"):
        return base

    settings = get_settings()
    ex_key = settings.exercisedb_api_key.strip()
    anim_url: str | None = None
    media_source = base["fallback_mode"]

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            if ex_key:
                url = f"https://exercisedb.p.rapidapi.com/exercises/name/{quote(exercise.name.lower())}"
                resp = await client.get(
                    url,
                    headers={
                        "X-RapidAPI-Key": ex_key,
                        "X-RapidAPI-Host": "exercisedb.p.rapidapi.com",
                    },
                )
                if resp.status_code == 200:
                    items = resp.json()
                    if isinstance(items, list) and items and items[0].get("gifUrl"):
                        anim_url = items[0]["gifUrl"]
                        media_source = "exercisedb"

            if not anim_url:
                wger_resp = await client.get(
                    "https://wger.de/api/v2/exercise/search/",
                    params={"term": exercise.name, "language": "english"},
                )
                if wger_resp.status_code == 200:
                    suggestions = wger_resp.json().get("suggestions") or []
                    for s in suggestions:
                        img = (s.get("data") or {}).get("image")
                        if img:
                            anim_url = img if str(img).startswith("http") else f"https://wger.de{img}"
                            media_source = "wger_public"
                            break
    except (httpx.HTTPError, ValueError):
        pass

    if anim_url:
        base["animation_url"] = anim_url
        base["fallback_mode"] = media_source
        _MEDIA_CACHE[exercise.slug] = base
    return base
