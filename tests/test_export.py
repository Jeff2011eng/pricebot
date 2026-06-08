from __future__ import annotations

import io
import json
from datetime import datetime, timezone

from pricebot.core.models import Product
from pricebot.report.export import to_rows, write_csv, write_json


def _p() -> Product:
    t = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return Product(
        platform="taobao",
        keyword="k",
        title="t1",
        price=12.34,
        sales=56,
        shop_name="测试店铺",
        shop_rating=None,
        url="https://example.com/p/1",
        img_url=None,
        raw_id=None,
        captured_at=t,
        value_tag="推荐",
        orginal_price=20.0,
        discount_rate=0.383,
    )


def test_to_rows_default_fields():
    rows = to_rows([_p()])
    assert rows == [
        {
            "title": "t1",
            "platform": "taobao",
            "price": 12.34,
            "orginal_price": 20.0,
            "discount_rate": 0.383,
            "sales": 56,
            "value_tag": "推荐",
            "shop_name": "测试店铺",
            "brand": None,
            "location": None,
            "url": "https://example.com/p/1",
        }
    ]


def test_write_json_stringio():
    buf = io.StringIO()
    write_json([_p()], buf)
    parsed = json.loads(buf.getvalue())
    assert parsed[0]["title"] == "t1"
    assert parsed[0]["value_tag"] == "推荐"
    assert parsed[0]["orginal_price"] == 20.0
    assert parsed[0]["shop_name"] == "测试店铺"


def test_write_csv_stringio():
    buf = io.StringIO()
    write_csv([_p()], buf)
    out = buf.getvalue().splitlines()
    assert out[0] == "title,platform,price,orginal_price,discount_rate,sales,value_tag,shop_name,brand,location,url"
    assert "t1" in out[1]
    assert "taobao" in out[1]
    assert "https://example.com/p/1" in out[1]
