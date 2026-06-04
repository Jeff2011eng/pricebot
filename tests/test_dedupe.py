from __future__ import annotations

from datetime import datetime, timezone

from pricebot.core.clean import clean_products
from pricebot.core.dedupe import dedupe_and_cluster
from pricebot.core.models import Product


def _p(
    *,
    platform: str,
    title: str,
    price,
    raw_id: str | None,
    shop_name: str | None = None,
    shop_rating=None,
    url: str = "u",
) -> Product:
    t = datetime(2020, 1, 1, tzinfo=timezone.utc)
    return Product(
        platform=platform,
        keyword="k",
        title=title,
        price=price,
        sales=None,
        shop_name=shop_name,
        shop_rating=shop_rating,
        url=url,
        img_url=None,
        raw_id=raw_id,
        captured_at=t,
    )


def test_clean_products_filters_invalid_price_and_clamps_rating():
    items = [
        _p(platform="taobao", title="A", price=0, raw_id="1"),
        _p(platform="taobao", title="B", price=-1, raw_id="2"),
        _p(platform="taobao", title="C", price="x", raw_id="3"),
        _p(platform="taobao", title="D", price=10, raw_id="4", shop_rating=6.2),
        _p(platform="taobao", title="E", price=10, raw_id="5", shop_rating=-1),
        _p(platform="taobao", title="F", price=10, raw_id="6", shop_rating="4.5"),
        _p(platform="taobao", title="G", price=10, raw_id="7", shop_rating="bad"),
    ]
    out = clean_products(items)
    assert [p.raw_id for p in out] == ["4", "5", "6", "7"]
    assert out[0].shop_rating == 5.0
    assert out[1].shop_rating == 0.0
    assert out[2].shop_rating == 4.5
    assert out[3].shop_rating is None


def test_dedupe_same_platform_raw_id():
    items = [
        _p(platform="taobao", title="A", price=10.0, raw_id="1", url="u1"),
        _p(platform="taobao", title="A2", price=11.0, raw_id="1", url="u2"),
        _p(platform="1688", title="A3", price=12.0, raw_id="1", url="u3"),
    ]
    out = dedupe_and_cluster(items)
    assert len(out) == 2
    assert [p.platform for p in out] == ["taobao", "1688"]


def test_dedupe_same_platform_fallback_key():
    items = [
        _p(platform="taobao", title="iPhone 15【官方】", price=10.001, raw_id=None, shop_name="s"),
        _p(platform="taobao", title="iphone 15 官方", price=10.0, raw_id=None, shop_name="s"),
        _p(platform="taobao", title="iphone 15 官方", price=10.0, raw_id=None, shop_name="s2"),
    ]
    out = dedupe_and_cluster(items)
    assert len(out) == 2
    assert [p.shop_name for p in out] == ["s", "s2"]


def test_cluster_cross_platform_similar_title():
    items = [
        _p(platform="taobao", title="iphone 15 官方", price=10.0, raw_id="1"),
        _p(platform="1688", title="iPhone15 官方", price=9.0, raw_id="2"),
    ]
    out = dedupe_and_cluster(items)
    assert out[0].cluster_id == out[1].cluster_id


def test_cluster_id_stable_by_first_appearance_order():
    items = [
        _p(platform="taobao", title="iphone 15 官方", price=10.0, raw_id="1"),
        _p(platform="1688", title="iPhone15 官方", price=9.0, raw_id="2"),
        _p(platform="taobao", title="airpods pro", price=99.0, raw_id="3"),
        _p(platform="1688", title="AirPods Pro", price=80.0, raw_id="4"),
    ]
    out = dedupe_and_cluster(items)
    assert [p.cluster_id for p in out] == ["c1", "c1", "c2", "c2"]
