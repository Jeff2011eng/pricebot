from __future__ import annotations

from datetime import datetime, timezone

from pricebot.core.models import Product
from pricebot.report.html_report import render_report_html


def _p() -> Product:
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return Product(
        platform="jd",
        keyword="耳机",
        title="蓝牙耳机 A",
        price=199.0,
        sales=1234,
        shop_name="测试店铺",
        shop_rating=None,
        url="https://example.com/p/2",
        img_url="https://img.example.com/a.jpg",
        raw_id=None,
        captured_at=t,
        value_tag="性价比高",
        orginal_price=299.0,
        discount_rate=0.3344,
        location="广东深圳",
        brand="测试品牌",
        shop_type="C",
    )


def test_report_v2_contains_sections():
    html = render_report_html(
        "耳机",
        products=[_p()],
        trend_points=[
            {
                "date": "2026-01-01",
                "cluster_id": "c1",
                "avg_price": 199.0,
                "min_price": 180.0,
                "max_price": 220.0,
            }
        ],
    )
    assert 'id="chart-dist"' in html
    assert 'id="chart-topn"' in html
    assert 'id="chart-trend"' in html
    assert 'id="chart-location"' in html
    assert 'filters-card' in html
    assert 'data-pricebot' in html
    assert '"products"' in html
    assert '"trend_points"' in html
    assert '"price"' in html
    assert '"platform"' in html
    assert '"value_tag"' in html
    assert '"img_url"' in html
    assert '"shop_name"' in html
    assert '"brand"' in html
    assert '"location"' in html
    assert '"orginal_price"' in html
    assert '"discount_rate"' in html
    assert 'id="filter-platform"' in html
    assert 'id="filter-recommend"' in html
    assert 'id="sort-by"' in html
    assert "chart.js@4" in html


def test_render_report_html_contains_table_and_chartjs():
    html = render_report_html(
        "耳机",
        products=[_p()],
        trend_points=[("2026-01-01", 180), ("2026-01-02", 199)],
    )
    assert "<!doctype html>" in html.lower()
    assert "cdn.jsdelivr.net" in html
    assert "chart.js@4" in html
    assert "<table>" in html
    assert "商品名" in html
    assert "平台" in html
    assert "价格" in html
    assert "销量" in html
    assert "店铺" in html
    assert "品牌" in html
    assert "发货地" in html
    assert "价值" in html
    assert "蓝牙耳机 A" in html
    assert "测试店铺" in html
    assert "广东深圳" in html
    assert "测试品牌" in html
