"""Tests for pipeline post-enrichment filters."""
from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import replace

from pricebot.core.models import Product
from pricebot.core.pipeline import PipelineConfig, _apply_filters


def _p(**overrides) -> Product:
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    defaults = dict(
        platform="taobao", keyword="k", title="t", price=10.0,
        sales=1, shop_name=None, shop_rating=None, url="u",
        img_url=None, raw_id=None, captured_at=t,
    )
    defaults.update(overrides)
    return Product(**defaults)


def test_no_filters_returns_all():
    products = [_p(), _p(), _p()]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp")
    assert _apply_filters(products, config) == products


def test_shop_type_filter_tmall():
    products = [
        _p(shop_type="天猫"),
        _p(shop_type="淘宝"),
        _p(shop_type="天猫"),
    ]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp", shop_type_filter="tmall")
    result = _apply_filters(products, config)
    assert len(result) == 2
    assert all(p.shop_type == "天猫" for p in result)


def test_shop_type_filter_c_shop():
    products = [
        _p(shop_type="天猫"),
        _p(shop_type="淘宝"),
        _p(shop_type="天猫"),
    ]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp", shop_type_filter="c_shop")
    result = _apply_filters(products, config)
    assert len(result) == 1
    assert result[0].shop_type == "淘宝"


def test_shop_type_filter_all_returns_all():
    products = [_p(shop_type="C"), _p(shop_type="天猫")]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp", shop_type_filter="all")
    assert len(_apply_filters(products, config)) == 2


def test_min_discount_filter():
    products = [
        _p(price=10.0, discount_rate=0.5),
        _p(price=20.0, discount_rate=0.1),
        _p(price=30.0, discount_rate=None),
    ]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp", min_discount=0.3)
    result = _apply_filters(products, config)
    assert len(result) == 1
    assert result[0].discount_rate == 0.5


def test_location_filter():
    products = [
        _p(location="广东深圳"),
        _p(location="浙江杭州"),
        _p(location="广东广州"),
        _p(location=None),
    ]
    config = PipelineConfig(platforms=["taobao"], out_dir="/tmp", location_filter="广东")
    result = _apply_filters(products, config)
    assert len(result) == 2
    assert all(p.location and "广东" in p.location for p in result)


def test_combined_filters():
    products = [
        _p(shop_type="天猫", discount_rate=0.5, location="广东深圳"),
        _p(shop_type="天猫", discount_rate=0.1, location="广东广州"),
        _p(shop_type="淘宝", discount_rate=0.5, location="广东深圳"),
    ]
    config = PipelineConfig(
        platforms=["taobao"], out_dir="/tmp",
        shop_type_filter="tmall", min_discount=0.3, location_filter="广东",
    )
    result = _apply_filters(products, config)
    assert len(result) == 1
    assert result[0].shop_type == "天猫"
    assert result[0].discount_rate == 0.5


def test_empty_products_returns_empty():
    config = PipelineConfig(
        platforms=["taobao"], out_dir="/tmp",
        shop_type_filter="tmall", min_discount=0.3,
    )
    assert _apply_filters([], config) == []
