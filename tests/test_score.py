from __future__ import annotations

from datetime import datetime, timezone

from pricebot.core.models import Product
from pricebot.core.score import score_and_tag


def _p(*, price: float, sales, shop_rating) -> Product:
    t = datetime(2020, 1, 1, tzinfo=timezone.utc)
    return Product(
        platform="taobao",
        keyword="k",
        title="t",
        price=price,
        sales=sales,
        shop_name=None,
        shop_rating=shop_rating,
        url="u",
        img_url=None,
        raw_id=None,
        captured_at=t,
    )


def test_score_price_lower_is_better_and_quantile_tags():
    items = [_p(price=float(i), sales=100, shop_rating=5.0) for i in range(1, 21)]
    out = score_and_tag(items)

    assert len(out) == 20
    assert all(o is not i for o, i in zip(out, items))

    assert out[0].value_tag == "推荐"
    assert [p.value_tag for p in out[1:4]] == ["性价比高", "性价比高", "性价比高"]
    assert all(p.value_tag == "一般" for p in out[4:])

    assert out[0].score > out[-1].score


def test_missing_sales_and_rating_are_treated_as_worst():
    good = _p(price=10.0, sales=100, shop_rating=5.0)
    missing = _p(price=10.0, sales=None, shop_rating=None)

    out = score_and_tag([good, missing])
    assert out[0].score > out[1].score
