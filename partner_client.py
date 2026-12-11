"""Calls the PARTNER application's REST API from our backend.

We never touch the partner's database - we only call GET {PARTNER_API_URL}/api/products.
If the partner is slow or down, we return a message instead of crashing,
so our own page keeps working.
"""

from datetime import datetime

import requests

# The last list we got successfully. Shown (marked "stale") when the partner is down.
_last_good = {"products": [], "fetched_at": None}


def _clean(item):
    """Keep only the contract fields; skip items that miss required fields."""
    required = ["id", "name", "price", "currency", "stock", "supplier"]
    if not isinstance(item, dict) or any(item.get(key) is None for key in required):
        return None
    return {
        "id": item["id"],
        "name": str(item["name"]),
        "description": str(item.get("description") or ""),
        "price": round(float(item["price"]), 2),
        "currency": str(item["currency"]),
        "stock": int(item["stock"]),
        "category": str(item.get("category") or ""),
        "supplier": str(item["supplier"]),
    }


def fetch_partner_products(base_url, partner_name, timeout_seconds=15):
    url = base_url.rstrip("/") + "/api/products"
    result = {
        "available": False,
        "stale": False,
        "partner": partner_name,
        "source": url,
        "message": None,
        "fetchedAt": None,
        "products": [],
    }

    if not base_url:
        result["message"] = "Partner API URL is not configured (set PARTNER_API_URL)."
        return result

    try:
        # timeout=(connect, read): max 5 s to connect, max 15 s to get the answer
        response = requests.get(url, timeout=(5, timeout_seconds),
                                headers={"Accept": "application/json"})
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise ValueError("partner did not return a JSON array")

        products = [p for p in (_clean(item) for item in data) if p is not None]
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        _last_good["products"] = products
        _last_good["fetched_at"] = now

        result.update(available=True, products=products, fetchedAt=now)

    except requests.Timeout:
        result["message"] = f"Partner API did not answer within {timeout_seconds} s."
    except Exception as error:  # connection refused, 500, bad JSON, ...
        result["message"] = f"Partner API is temporarily unavailable ({type(error).__name__})."

    if not result["available"] and _last_good["products"]:
        result["stale"] = True
        result["products"] = _last_good["products"]
        result["fetchedAt"] = _last_good["fetched_at"]
        result["message"] += " Showing the last known products."

    return result
