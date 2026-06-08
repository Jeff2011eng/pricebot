from __future__ import annotations

from datetime import datetime, timezone

from pricebot.providers.onebound_provider import OneboundProvider, parse_search_item
from pricebot.core.models import Product


def test_parse_search_item_taobao_builds_url_and_parses_fields():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    raw = {
        "title": "测试商品",
        "price": "12.34",
        "sales": "1,234人付款",
        "pic_url": "https://img.example.com/a.jpg",
        "num_iid": "123",
    }
    p = parse_search_item("taobao", "kw", raw, captured_at)
    assert p is not None
    assert p.title == "测试商品"
    assert p.price == 12.34
    assert p.sales == 1234
    assert p.img_url == "https://img.example.com/a.jpg"
    assert p.raw_id == "123"
    assert p.url == "https://item.taobao.com/item.htm?id=123"
    assert p.platform == "taobao"
    assert p.keyword == "kw"
    assert p.captured_at == captured_at


def test_parse_search_item_1688_builds_url_when_missing():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    raw = {
        "title": "1688商品",
        "price": 9.9,
        "sales": "200",
        "pic_url": "https://img.example.com/b.jpg",
        "num_iid": 987,
    }
    p = parse_search_item("1688", "kw", raw, captured_at)
    assert p is not None
    assert p.url == "https://detail.1688.com/offer/987.html"


def test_parse_search_item_invalid_price_returns_none():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    raw = {"title": "坏数据", "price": "N/A", "sales": "10", "num_iid": "1"}
    assert parse_search_item("taobao", "kw", raw, captured_at) is None


def test_parse_search_item_extracts_orginal_price():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    raw = {
        "title": "打折商品",
        "price": "50.00",
        "orginal_price": "100.00",
        "sales": "10",
        "pic_url": "u",
        "num_iid": "1",
    }
    p = parse_search_item("taobao", "kw", raw, captured_at)
    assert p is not None
    assert p.orginal_price == 100.0

    # also test reserve_price fallback
    raw2 = {
        "title": "reserve",
        "price": "30.00",
        "reserve_price": "60.00",
        "sales": "5",
        "pic_url": "u",
        "num_iid": "2",
    }
    p2 = parse_search_item("taobao", "kw", raw2, captured_at)
    assert p2 is not None
    assert p2.orginal_price == 60.0


def test_parse_search_item_no_orginal_price():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    raw = {
        "title": "无原价",
        "price": "25.00",
        "sales": "3",
        "pic_url": "u",
        "num_iid": "3",
    }
    p = parse_search_item("taobao", "kw", raw, captured_at)
    assert p is not None
    assert p.orginal_price is None


def test_onebound_provider_paginates_until_limit_and_filters_invalid():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class FakeClient:
        def __init__(self):
            self.pages: list[int] = []

        def taobao_item_search(self, *, q: str, page: int | None = None, page_size: int | None = None, sort=None, cat=None, start_price=None, end_price=None):
            self.pages.append(page or 1)
            if page == 1:
                return {
                    "items": [
                        {"title": "a", "price": "1.0", "sales": "1", "pic_url": "u", "num_iid": "1"},
                        {"title": "bad", "price": "N/A", "sales": "2", "pic_url": "u", "num_iid": "2"},
                    ]
                }
            if page == 2:
                return {"items": [{"title": "b", "price": "2.0", "sales": "3", "pic_url": "u", "num_iid": "3"}]}
            return {"items": []}

    c = FakeClient()
    provider = OneboundProvider(client=c, platform="taobao", captured_at=captured_at)
    out = provider.search("kw", limit=2)
    assert [p.title for p in out] == ["a", "b"]
    assert c.pages == [1, 2]


def test_enrich_detail_extracts_all_fields():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class FakeClient:
        def taobao_item_detail(self, *, num_iid, is_promotion=None):
            return {"item": {
                "sales": "500",
                "location": "广东深圳",
                "brand": "测试品牌",
                "shop_type": "B",
                "favcount": "1234",
                "express_fee": "0.00",
                "orginal_price": "199.00",
            }}

    product = Product(
        platform="taobao", keyword="k", title="t", price=99.0,
        sales=None, shop_name=None, shop_rating=None, url="u",
        img_url=None, raw_id="123", captured_at=captured_at,
    )
    c = FakeClient()
    provider = OneboundProvider(client=c, platform="taobao")
    result = provider.enrich_detail(product)

    assert result.sales == 500
    assert result.location == "广东深圳"
    assert result.brand == "测试品牌"
    assert result.shop_type == "天猫"  # B normalized to 天猫
    assert result.favcount == 1234
    assert result.express_fee == 0.0
    assert result.orginal_price == 199.0


def test_enrich_detail_skips_if_no_raw_id():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class FakeClient:
        def taobao_item_detail(self, **kw):
            raise RuntimeError("should not be called")

    product = Product(
        platform="taobao", keyword="k", title="t", price=99.0,
        sales=None, shop_name=None, shop_rating=None, url="u",
        img_url=None, raw_id=None, captured_at=captured_at,
    )
    c = FakeClient()
    provider = OneboundProvider(client=c, platform="taobao")
    result = provider.enrich_detail(product)
    assert result is product  # unchanged


def test_search_passes_sort_and_price_params():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class FakeClient:
        def __init__(self):
            self.last_params = {}

        def taobao_item_search(self, *, q, page=None, page_size=None, sort=None, cat=None, start_price=None, end_price=None):
            self.last_params = {"sort": sort, "start_price": start_price, "end_price": end_price}
            return {"items": [{"title": "x", "price": "1.0", "sales": "1", "pic_url": "u", "num_iid": "1"}]}

    c = FakeClient()
    provider = OneboundProvider(client=c, platform="taobao", captured_at=captured_at)
    provider.search("kw", limit=5, sort="price_asc", start_price=10, end_price=100)
    assert c.last_params["sort"] == "price_asc"
    assert c.last_params["start_price"] == 10
    assert c.last_params["end_price"] == 100
