from __future__ import annotations

from dataclasses import replace
from math import isfinite
from typing import Iterable, Optional

from pricebot.core.models import Product


def _coerce_finite_float(v: object) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        x = float(v)
        return x if isfinite(x) else None
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return None
        try:
            x = float(s)
        except ValueError:
            return None
        return x if isfinite(x) else None
    return None


def _clamp(x: float, lo: float, hi: float) -> float:
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def clean_products(products: Iterable[Product]) -> list[Product]:
    out: list[Product] = []
    for p in products:
        price = _coerce_finite_float(p.price)
        if price is None or price <= 0:
            continue

        rating = _coerce_finite_float(p.shop_rating)
        if rating is not None:
            rating = _clamp(rating, 0.0, 5.0)

        if price != p.price or rating != p.shop_rating:
            out.append(replace(p, price=price, shop_rating=rating))
        else:
            out.append(p)
    return out
