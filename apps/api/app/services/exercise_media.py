from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.models import Exercise

settings = get_settings()

# In-memory cache for resolved ExerciseDB/MuscleWiki assets
_MEDIA_CACHE: dict[str, dict[str, Any]] = {}


def resolve_exercise_media(exercise: Exercise) -> dict[str, Any]:
    """
    Layer 3 Media & Video Fallback Pipeline:
    1. External Exercise Animation API (ExerciseDB / MuscleWiki) with local cache.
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
