from __future__ import annotations

import re
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Optional

from pricebot.core.models import Product
from pricebot.providers.onebound_gateway import OneboundGatewayClient, OneboundGatewayError, coerce_items


_FLOAT_RE = re.compile(r"(\d+(?:\.\d+)?)")
_INT_RE = re.compile(r"(\d+)")


def _pick_first(raw: dict[str, Any], keys: list[str]) -> Any:
    for k in keys:
        if k in raw and raw[k] not in (None, ""):
            return raw[k]
    return None


def _parse_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    if isinstance(v, str):
        s = v.replace(",", "").strip()
        m = _FLOAT_RE.search(s)
        if not m:
            return None
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _parse_int(v: Any) -> Optional[int]:
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        try:
            return int(v)
        except (TypeError, ValueError):
            return None
    if isinstance(v, str):
        s = v.replace(",", "").strip()
        m = _INT_RE.search(s)
        if not m:
            return None
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def _coerce_str(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip()
        return s or None
    if isinstance(v, (int, float)):
        return str(v)
    return None


def _extract_raw_id(raw: dict[str, Any]) -> Optional[str]:
    v = _pick_first(
        raw,
        [
            "raw_id",
            "num_iid",
            "numIid",
            "item_id",
            "itemId",
            "offer_id",
            "offerId",
            "id",
        ],
    )
    return _coerce_str(v)


def parse_search_item(
    platform: str,
    keyword: str,
    raw: dict[str, Any],
    captured_at: datetime,
) -> Optional[Product]:
    title = _coerce_str(_pick_first(raw, ["title", "name", "item_title", "itemTitle"]))
    if not title:
        return None

    raw_id = _extract_raw_id(raw)

    price = _parse_float(
        _pick_first(
            raw,
            [
                "price",
                "promotion_price",
                "zk_final_price",
                "reserve_price",
                "min_price",
                "max_price",
            ],
        )
    )
    if price is None:
        return None

    sales = _parse_int(_pick_first(raw, ["sales", "volume", "sold", "deal_cnt", "dealCnt"]))
    img_url = _coerce_str(
        _pick_first(raw, ["pic_url", "pict_url", "img_url", "image_url", "img", "image"])
    )

    url = _coerce_str(_pick_first(raw, ["url", "detail_url", "item_url", "click_url"]))
    if not url and raw_id:
        if platform == "taobao":
            url = f"https://item.taobao.com/item.htm?id={raw_id}"
        if platform == "1688":
            url = f"https://detail.1688.com/offer/{raw_id}.html"
    if not url:
        return None

    shop_name = _coerce_str(_pick_first(raw, ["shop_name", "shopName", "seller_nick", "sellerNick"]))
    shop_rating = _parse_float(_pick_first(raw, ["shop_rating", "shopRating", "seller_rate", "sellerRate"]))

    orginal_price = _parse_float(
        _pick_first(raw, ["orginal_price", "original_price", "reserve_price"])
    )

    # try to get location from search results (1688 often has "area")
    location = _coerce_str(_pick_first(raw, ["location", "area", "item_location", "send_address"]))

    return Product(
        platform=platform,
        keyword=keyword,
        title=title,
        price=price,
        sales=sales,
        shop_name=shop_name,
        shop_rating=shop_rating,
        url=url,
        img_url=img_url,
        raw_id=raw_id,
        captured_at=captured_at,
        orginal_price=orginal_price,
        location=location or None,
    )


def _extract_sales_from_detail(data: dict[str, Any]) -> Optional[int]:
    """Extract sales from item detail API response."""
    raw: Any = data.get("item") or data.get("data", {}) or data
    if isinstance(raw, dict):
        for k in ("sales", "volume", "sold", "deal_cnt", "dealCnt", "item_sales"):
            v = raw.get(k)
            parsed = _parse_int(v)
            if parsed is not None:
                return parsed
    return None


def _extract_detail_fields(data: dict[str, Any]) -> dict[str, Any]:
    """Extract detail fields from item detail API response."""
    raw: Any = data.get("item") or data.get("data", {}) or data
    if not isinstance(raw, dict):
        return {}
    fields: dict[str, Any] = {}

    # location
    loc = _coerce_str(_pick_first(raw, ["location", "item_location", "send_address", "ship_from", "area"]))
    if loc:
        fields["location"] = loc

    # brand
    brand = _coerce_str(_pick_first(raw, ["brand", "brandName", "brand_name"]))
    if brand:
        fields["brand"] = brand

    # shop_type / tmall — normalize to "天猫" or "淘宝"
    shop_type = _coerce_str(_pick_first(raw, ["shop_type", "shopType"]))
    if not shop_type:
        tmall = raw.get("tmall")
        if tmall is True or tmall == "true":
            shop_type = "B"
        elif tmall is False or tmall == "false":
            shop_type = "C"
    # normalize: B/天猫 → "天猫", C/淘宝 → "淘宝"
    if shop_type:
        if shop_type in ("B", "天猫"):
            shop_type = "天猫"
        elif shop_type in ("C", "淘宝"):
            shop_type = "淘宝"
        fields["shop_type"] = shop_type

    # favcount
    fav = _parse_int(_pick_first(raw, ["favcount", "fav_count", "favorite_count"]))
    if fav is not None:
        fields["favcount"] = fav

    # min_num (minimum order quantity, mainly 1688)
    min_num = _parse_int(_pick_first(raw, ["min_num", "minNum", "min_order", "moq"]))
    if min_num is not None:
        fields["min_num"] = min_num

    # express_fee
    fee = _parse_float(_pick_first(raw, ["express_fee", "freight", "shipping_fee", "post_fee"]))
    if fee is not None:
        fields["express_fee"] = fee

    # orginal_price from detail (may be more accurate than search)
    if "orginal_price" not in raw:
        # try nested seller_info or directly
        pass
    orig = _parse_float(_pick_first(raw, ["orginal_price", "original_price", "reserve_price"]))
    if orig is not None:
        fields["orginal_price"] = orig

    return fields


@dataclass
class OneboundProvider:
    client: OneboundGatewayClient
    platform: str
    captured_at: Optional[datetime] = None
    page_size: int = 40

    def enrich_detail(self, product: Product) -> Product:
        """Fetch item detail and update with sales + detail fields."""
        raw_id = product.raw_id
        if not raw_id:
            return product
        platform = self.platform
        if platform in {"alibaba_1688", "alibaba1688"}:
            platform = "1688"
        try:
            if platform == "taobao":
                data = self.client.taobao_item_detail(num_iid=raw_id, is_promotion=True)
            elif platform == "1688":
                data = self.client.alibaba_1688_item_detail(num_iid=raw_id, sales_data=True)
            else:
                return product
            updates: dict[str, Any] = {}
            sales = _extract_sales_from_detail(data)
            if sales is not None:
                updates["sales"] = sales
            detail = _extract_detail_fields(data)
            # orginal_price: only override if detail has one and product doesn't
            if "orginal_price" in detail and product.orginal_price is None:
                updates["orginal_price"] = detail.pop("orginal_price")
            elif "orginal_price" in detail:
                detail.pop("orginal_price")
            updates.update(detail)
            if updates:
                return replace(product, **updates)
        except OneboundGatewayError:
            pass
        return product

    def search(self, keyword: str, limit: int, *,
               start_price: Optional[float] = None,
               end_price: Optional[float] = None,
               sort: Optional[str] = None) -> list[Product]:
        if limit <= 0:
            return []

        platform = self.platform
        if platform in {"alibaba_1688", "alibaba1688"}:
            platform = "1688"

        captured_at = self.captured_at or datetime.now(timezone.utc)

        out: list[Product] = []
        page = 1
        while len(out) < limit:
            page_size = min(self.page_size, max(1, limit - len(out)))
            try:
                if platform == "taobao":
                    data = self.client.taobao_item_search(
                        q=keyword, page=page, page_size=page_size,
                        sort=sort, start_price=start_price, end_price=end_price,
                    )
                elif platform == "1688":
                    data = self.client.alibaba_1688_item_search(
                        q=keyword, page=page, page_size=page_size,
                        sort=sort, start_price=start_price, end_price=end_price,
                    )
                else:
                    raise ValueError(f"Unsupported platform: {platform}")
            except OneboundGatewayError:
                if out:
                    break
                raise

            items_any: Any = data.get("items")
            if items_any is None and isinstance(data.get("data"), dict):
                items_any = data["data"].get("items")
            items = coerce_items(items_any)
            if not items:
                break

            for raw in items:
                if not isinstance(raw, dict):
                    continue
                p = parse_search_item(platform, keyword, raw, captured_at)
                if p is None:
                    continue
                out.append(p)
                if len(out) >= limit:
                    break

            page += 1
            time.sleep(0.2)

        return out
