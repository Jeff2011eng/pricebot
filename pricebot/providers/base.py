from __future__ import annotations

from typing import Protocol

from pricebot.core.models import Product


class ProductProvider(Protocol):
    def search(self, keyword: str, limit: int) -> list[Product]: ...
