from __future__ import annotations

from dataclasses import replace
from math import ceil, isfinite
from typing import Iterable, List, Optional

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


def _min_max_norm(values: list[float], invert: bool) -> list[float]:
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    if hi == lo:
        return [1.0] * len(values)
    if invert:
        denom = hi - lo
        return [(hi - v) / denom for v in values]
    denom = hi - lo
    return [(v - lo) / denom for v in values]


def _min_max_norm_optional(values: List[Optional[float]], invert: bool) -> List[float]:
    if not values:
        return []
    present = [v for v in values if v is not None]
    if not present:
        return [0.0] * len(values)
    lo = min(present)
    hi = max(present)
    if hi == lo:
        return [0.0 if v is None else 1.0 for v in values]
    denom = hi - lo
    if invert:
        return [0.0 if v is None else (hi - v) / denom for v in values]
    return [0.0 if v is None else (v - lo) / denom for v in values]


def score_and_tag(
    products: Iterable[Product], w_price: float = 0.5, w_sales: float = 0.3, w_rating: float = 0.2
) -> list[Product]:
    items = list(products)
    if not items:
        return []

    prices = [float(p.price) for p in items]

    price_n = _min_max_norm(prices, invert=True)
    sales_n = _min_max_norm_optional([_coerce_finite_float(p.sales) for p in items], invert=False)
    rating_n = _min_max_norm_optional([_coerce_finite_float(p.shop_rating) for p in items], invert=False)

    total_w = w_price + w_sales + w_rating
    if total_w > 0:
        wp = w_price / total_w
        ws = w_sales / total_w
        wr = w_rating / total_w
    else:
        wp = ws = wr = 0.0

    scores = [wp * price_n[i] + ws * sales_n[i] + wr * rating_n[i] for i in range(len(items))]

    n = len(items)
    recommend_n = min(n, max(1, int(ceil(n * 0.05))))
    high_value_n = min(n, max(recommend_n, int(ceil(n * 0.20))))

    order = sorted(range(n), key=lambda i: (-scores[i], i))
    idx_to_tag: dict[int, str] = {}
    for rank, i in enumerate(order):
        if rank < recommend_n:
            idx_to_tag[i] = "推荐"
        elif rank < high_value_n:
            idx_to_tag[i] = "性价比高"
        else:
            idx_to_tag[i] = "一般"

    return [replace(p, score=scores[i], value_tag=idx_to_tag[i]) for i, p in enumerate(items)]
