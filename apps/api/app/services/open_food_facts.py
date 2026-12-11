from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

_USER_AGENT = "AetheriaOS/0.1 (https://aetheria.app)"


def _map_off_product(product: dict[str, Any], barcode: str | None = None) -> dict[str, Any]:
    nutriments = product.get("nutriments") or {}
    kcal = float(nutriments.get("energy-kcal_100g") or 0.0)
    protein = float(nutriments.get("proteins_100g") or 0.0)
    carbs = float(nutriments.get("carbohydrates_100g") or 0.0)
    fats = float(nutriments.get("fat_100g") or 0.0)

    return {
        "source": "open_food_facts",
        "barcode": barcode or product.get("code"),
        "name": (product.get("product_name") or product.get("generic_name") or "Unknown Packaged Food").strip(),
        "brand": (product.get("brands") or "").strip() or None,
        "default_state": "cooked",
        "raw_to_cooked_yield": 1.0,
        "kcal_per_100g": round(kcal, 1),
        "protein_g": round(protein, 1),
        "carbs_g": round(carbs, 1),
        "fats_g": round(fats, 1),
        "micros_json": {
            "fiber_g": round(float(nutriments.get("fiber_100g") or 0.0), 2),
            "sodium_mg": round(float(nutriments.get("sodium_100g") or 0.0) * 1000.0, 1),
            "calcium_mg": round(float(nutriments.get("calcium_100g") or 0.0) * 1000.0, 1),
            "iron_mg": round(float(nutriments.get("iron_100g") or 0.0) * 1000.0, 2),
            "potassium_mg": round(float(nutriments.get("potassium_100g") or 0.0) * 1000.0, 1),
            "vit_c_mg": round(float(nutriments.get("vitamin-c_100g") or 0.0) * 1000.0, 2),
            "magnesium_mg": round(float(nutriments.get("magnesium_100g") or 0.0) * 1000.0, 1),
            "zinc_mg": round(float(nutriments.get("zinc_100g") or 0.0) * 1000.0, 2),
        },
        "image_url": product.get("image_front_small_url") or product.get("image_url"),
    }


async def lookup_barcode(barcode: str) -> dict[str, Any] | None:
    """Zero-key Open Food Facts v2 barcode lookup."""
    clean = "".join(ch for ch in barcode if ch.isdigit())
    if len(clean) < 6 or len(clean) > 18:
        return None
    url = f"https://world.openfoodfacts.org/api/v2/product/{quote(clean)}.json"
    try:
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": _USER_AGENT}) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return None
            data = resp.json()
            if data.get("status") != 1 or not data.get("product"):
                return None
            return _map_off_product(data["product"], barcode=clean)
    except (httpx.HTTPError, ValueError):
        return None


async def search_open_food_facts(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Zero-key Open Food Facts full-text search for packaged/global foods."""
    cleaned = query.strip()[:80]
    if not cleaned:
        return []
    params = {
        "search_terms": cleaned,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": max(1, min(limit, 25)),
    }
    try:
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": _USER_AGENT}) as client:
            resp = await client.get("https://world.openfoodfacts.org/cgi/search.pl", params=params)
            if resp.status_code != 200:
                return []
            products = resp.json().get("products") or []
            return [_map_off_product(p) for p in products if p.get("product_name")]
    except (httpx.HTTPError, ValueError):
        return []
