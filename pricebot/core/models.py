from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


_product_dataclass = (
    dataclass(frozen=True, slots=True)
    if sys.version_info >= (3, 10)
    else dataclass(frozen=True)
)


@_product_dataclass
class Product:
    platform: str
    keyword: str
    title: str
    price: float
    sales: Optional[int]
    shop_name: Optional[str]
    shop_rating: Optional[float]
    url: str
    img_url: Optional[str]
    raw_id: Optional[str]
    captured_at: datetime
    cluster_id: Optional[str] = None
    score: Optional[float] = None
    value_tag: Optional[str] = None
