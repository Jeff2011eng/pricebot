from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from pricebot.core.models import Product
from pricebot.store.sqlite import SqliteStore


def _p(*, keyword: str, cluster_id: str, price: float, captured_at: datetime) -> Product:
    return Product(
        platform="taobao",
        keyword=keyword,
        title="t",
        price=price,
        sales=1,
        shop_name=None,
        shop_rating=None,
        url="u",
        img_url=None,
        raw_id=None,
        captured_at=captured_at,
        cluster_id=cluster_id,
        score=0.1,
        value_tag="一般",
    )


def test_sqlite_store_write_finish_and_query_trend(tmp_path):
    db = tmp_path / "pricebot.db"
    store = SqliteStore(str(db))
    store.init()

    run_id = store.create_run(keyword="k", platforms=["taobao"], limit=10)
    t1 = datetime(2020, 1, 1, 0, 0, tzinfo=timezone.utc)
    t2 = datetime(2020, 1, 2, 0, 0, tzinfo=timezone.utc)
    t3 = datetime(2020, 1, 3, 0, 0, tzinfo=timezone.utc)
    store.insert_products(
        run_id,
        [
            _p(keyword="k", cluster_id="c1", price=10.0, captured_at=t1),
            _p(keyword="k", cluster_id="c1", price=12.0, captured_at=t2),
            _p(keyword="k", cluster_id="c1", price=8.0, captured_at=t3),
            _p(keyword="k", cluster_id="c2", price=20.0, captured_at=t3),
        ],
    )

    store.finish_run(run_id, status="ok")
    with sqlite3.connect(str(db)) as conn:
        row = conn.execute("SELECT status, error, finished_at FROM runs WHERE id = ?", (run_id,)).fetchone()
        assert row[0] == "ok"
        assert row[1] is None
        assert row[2]

    points = store.query_trend(keyword="k", days=1)
    assert points == [
        {"date": "2020-01-02", "cluster_id": "c1", "min_price": 12.0, "max_price": 12.0, "avg_price": 12.0},
        {"date": "2020-01-03", "cluster_id": "c1", "min_price": 8.0, "max_price": 8.0, "avg_price": 8.0},
        {"date": "2020-01-03", "cluster_id": "c2", "min_price": 20.0, "max_price": 20.0, "avg_price": 20.0},
    ]


def test_query_trend_empty_keyword_returns_empty(tmp_path):
    db = tmp_path / "pricebot.db"
    store = SqliteStore(str(db))
    store.init()
    assert store.query_trend(keyword="missing", days=30) == []


def test_query_trend_days_non_positive_returns_empty(tmp_path):
    db = tmp_path / "pricebot.db"
    store = SqliteStore(str(db))
    store.init()
    assert store.query_trend(keyword="k", days=0) == []
    assert store.query_trend(keyword="k", days=-1) == []
