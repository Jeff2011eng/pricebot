from __future__ import annotations

import json
from dataclasses import is_dataclass
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template
from typing import Any, Iterable, Mapping


TABLE_FIELDS = (
    "title", "platform", "price", "orginal_price", "discount_rate",
    "sales", "score", "value_tag", "cluster_id",
    "img_url", "shop_name", "brand", "location", "shop_type",
    "favcount", "min_num", "express_fee", "url",
)


def _get_value(obj: Any, key: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, Mapping):
        return obj.get(key)
    if is_dataclass(obj):
        return getattr(obj, key, None)
    return getattr(obj, key, None)


def _to_display(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def _normalize_trend_points(trend_points: Iterable[Any]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for p in trend_points:
        if isinstance(p, Mapping):
            x = p.get("x") or p.get("date") or p.get("label") or p.get("t")
            y = (
                p.get("avg_price")
                or p.get("y")
                or p.get("value")
                or p.get("v")
            )
            cid = p.get("cluster_id") or p.get("cluster") or ""
            out.append([x, y, cid])
            continue
        if isinstance(p, (list, tuple)) and len(p) >= 3:
            out.append([p[0], p[1], p[2]])
            continue
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            out.append([p[0], p[1], ""])
            continue
        out.append([None, None, ""])
    return out


def _template_path() -> Path:
    return Path(__file__).resolve().parent / "templates" / "report.html"


def _load_template_text() -> str:
    p = _template_path()
    return p.read_text(encoding="utf-8")


def render_report_html(keyword: str, products: Iterable[Any], trend_points: Iterable[Any]) -> str:
    tpl = Template(_load_template_text())
    products_rows: list[dict[str, Any]] = []
    rows_html: list[str] = []
    for p in products:
        title = escape(_to_display(_get_value(p, "title")))
        platform = escape(_to_display(_get_value(p, "platform")))
        price_raw = _get_value(p, "price")
        price = escape(_to_display(price_raw))
        orginal_price_raw = _get_value(p, "orginal_price")
        discount_rate_raw = _get_value(p, "discount_rate")
        sales_raw = _get_value(p, "sales")
        sales = escape(_to_display(sales_raw))
        value_tag_raw = _get_value(p, "value_tag")
        value_tag = escape(_to_display(value_tag_raw))
        url_raw = _to_display(_get_value(p, "url"))
        url = escape(url_raw)
        img_url_raw = _to_display(_get_value(p, "img_url"))
        shop_name_raw = _get_value(p, "shop_name")
        shop_name = escape(_to_display(shop_name_raw))
        brand_raw = _get_value(p, "brand")
        brand = escape(_to_display(brand_raw))
        location_raw = _get_value(p, "location")
        location = escape(_to_display(location_raw))

        url_cell = f'<a href="{url}" target="_blank" rel="noopener noreferrer">链接</a>' if url else ""
        pill_cls = "pill-rec" if value_tag == "推荐" else "pill-good" if value_tag == "性价比高" else "pill-avg"
        value_tag_cell = f'<span class="pill {pill_cls}">{value_tag}</span>' if value_tag else ""

        # thumbnail
        img_cell = f'<img src="{escape(img_url_raw)}" class="thumb" loading="lazy" />' if img_url_raw else ""

        # price with discount
        if orginal_price_raw and discount_rate_raw is not None and float(discount_rate_raw) > 0:
            price_cell = (
                f'<span class="price-now">¥{price}</span>'
                f'<del class="price-orig">¥{_to_display(orginal_price_raw)}</del>'
                f'<span class="discount-badge">-{discount_rate_raw:.0%}</span>'
            )
        else:
            price_cell = f'<span class="price-now">¥{price}</span>'

        rows_html.append(
            "<tr>"
            f'<td class="cell-img">{img_cell}</td>'
            f"<td>{title}</td>"
            f"<td>{platform}</td>"
            f'<td class="num">{price_cell}</td>'
            f'<td class="num">{sales}</td>'
            f"<td>{shop_name}</td>"
            f"<td>{brand}</td>"
            f"<td>{location}</td>"
            f"<td>{value_tag_cell}</td>"
            f'<td class="cell-link">{url_cell}</td>'
            "</tr>"
        )
        products_rows.append(
            {
                "title": _get_value(p, "title"),
                "platform": _get_value(p, "platform"),
                "price": price_raw,
                "orginal_price": orginal_price_raw,
                "discount_rate": discount_rate_raw,
                "sales": sales_raw,
                "value_tag": value_tag_raw,
                "url": _get_value(p, "url"),
                "img_url": _get_value(p, "img_url"),
                "shop_name": shop_name_raw,
                "brand": brand_raw,
                "location": location_raw,
                "shop_type": _get_value(p, "shop_type"),
                "favcount": _get_value(p, "favcount"),
                "min_num": _get_value(p, "min_num"),
                "express_fee": _get_value(p, "express_fee"),
            }
        )
    trend_points_list = list(trend_points)
    trend_norm = _normalize_trend_points(trend_points_list)
    generated_at = datetime.now(timezone.utc).astimezone().replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")
    data_pricebot_json = json.dumps(
        {"products": products_rows, "trend_points": trend_points_list},
        ensure_ascii=False,
    ).replace("</", "<\\/")
    return tpl.safe_substitute(
        keyword=escape(keyword),
        generated_at=escape(generated_at),
        table_rows="\n".join(rows_html) if rows_html else "",
        trend_points_json=json.dumps(trend_norm, ensure_ascii=False),
        data_pricebot_json=data_pricebot_json,
    )
