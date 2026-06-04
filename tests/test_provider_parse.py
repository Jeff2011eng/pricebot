from __future__ import annotations

from datetime import datetime, timezone

from pricebot.providers.onebound_provider import OneboundProvider, parse_search_item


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


def test_onebound_provider_paginates_until_limit_and_filters_invalid():
    captured_at = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class FakeClient:
        def __init__(self):
            self.pages: list[int] = []

        def taobao_item_search(self, *, q: str, page: int | None = None, page_size: int | None = None, sort=None, cat=None):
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
