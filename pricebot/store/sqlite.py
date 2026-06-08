from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from pricebot.core.models import Product


_NEW_COLUMNS: list[tuple[str, str]] = [
    ("orginal_price", "REAL"),
    ("location", "TEXT"),
    ("brand", "TEXT"),
    ("shop_type", "TEXT"),
    ("favcount", "INTEGER"),
    ("min_num", "INTEGER"),
    ("express_fee", "REAL"),
    ("discount_rate", "REAL"),
]


def _to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat()
    return dt.astimezone(timezone.utc).isoformat()


def _parse_iso(dt: str) -> datetime:
    x = datetime.fromisoformat(dt)
    if x.tzinfo is None:
        return x.replace(tzinfo=timezone.utc)
    return x.astimezone(timezone.utc)


class SqliteStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL,
                    platforms TEXT NOT NULL,
                    run_limit INTEGER,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    status TEXT,
                    error TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    platform TEXT NOT NULL,
                    keyword TEXT NOT NULL,
                    title TEXT NOT NULL,
                    price REAL NOT NULL,
                    sales INTEGER,
                    shop_name TEXT,
                    shop_rating REAL,
                    url TEXT NOT NULL,
                    img_url TEXT,
                    raw_id TEXT,
                    orginal_price REAL,
                    location TEXT,
                    brand TEXT,
                    shop_type TEXT,
                    favcount INTEGER,
                    min_num INTEGER,
                    express_fee REAL,
                    discount_rate REAL,
                    cluster_id TEXT,
                    score REAL,
                    value_tag TEXT,
                    captured_at TEXT NOT NULL,
                    FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_products_keyword_captured_at ON products(keyword, captured_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_products_keyword_cluster_captured_at ON products(keyword, cluster_id, captured_at)"
            )
            # migrate: add new columns if missing
            for col_name, col_type in _NEW_COLUMNS:
                try:
                    conn.execute(f"ALTER TABLE products ADD COLUMN {col_name} {col_type}")
                except sqlite3.OperationalError:
                    pass

    def create_run(self, keyword: str, platforms: list[str], limit: Optional[int] = None) -> int:
        started_at = _to_utc_iso(datetime.now(timezone.utc))
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO runs(keyword, platforms, run_limit, started_at, finished_at, status, error)
                VALUES (?, ?, ?, ?, NULL, NULL, NULL)
                """,
                (keyword, json.dumps(platforms, ensure_ascii=False), limit, started_at),
            )
            return int(cur.lastrowid)

    def insert_products(self, run_id: int, products: Iterable[Product]) -> None:
        rows: list[tuple[object, ...]] = []
        for p in products:
            rows.append(
                (
                    run_id,
                    p.platform,
                    p.keyword,
                    p.title,
                    float(p.price),
                    p.sales,
                    p.shop_name,
                    p.shop_rating,
                    p.url,
                    p.img_url,
                    p.raw_id,
                    p.orginal_price,
                    p.location,
                    p.brand,
                    p.shop_type,
                    p.favcount,
                    p.min_num,
                    p.express_fee,
                    p.discount_rate,
                    p.cluster_id,
                    p.score,
                    p.value_tag,
                    _to_utc_iso(p.captured_at),
                )
            )

        if not rows:
            return

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO products(
                    run_id, platform, keyword, title, price, sales, shop_name, shop_rating,
                    url, img_url, raw_id, orginal_price, location, brand, shop_type,
                    favcount, min_num, express_fee, discount_rate,
                    cluster_id, score, value_tag, captured_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def finish_run(self, run_id: int, status: str, error: Optional[str] = None) -> None:
        finished_at = _to_utc_iso(datetime.now(timezone.utc))
        with self._connect() as conn:
            conn.execute(
                "UPDATE runs SET finished_at = ?, status = ?, error = ? WHERE id = ?",
                (finished_at, status, error, run_id),
            )

    def query_trend(self, keyword: str, days: int) -> list[dict[str, object]]:
        if days <= 0:
            return []

        with self._connect() as conn:
            row = conn.execute(
                "SELECT MAX(captured_at) AS max_ts FROM products WHERE keyword = ?",
                (keyword,),
            ).fetchone()
            max_ts = row["max_ts"] if row else None
            if not max_ts:
                return []

            max_dt = _parse_iso(str(max_ts))
            start_dt = max_dt - timedelta(days=days)
            start_ts = _to_utc_iso(start_dt)
            end_ts = _to_utc_iso(max_dt)

            cur = conn.execute(
                """
                SELECT
                    substr(captured_at, 1, 10) AS date,
                    cluster_id AS cluster_id,
                    MIN(price) AS min_price,
                    MAX(price) AS max_price,
                    AVG(price) AS avg_price
                FROM products
                WHERE keyword = ?
                  AND captured_at >= ?
                  AND captured_at <= ?
                GROUP BY date, cluster_id
                ORDER BY date ASC, cluster_id ASC
                """,
                (keyword, start_ts, end_ts),
            )
            out: list[dict[str, object]] = []
            for r in cur.fetchall():
                out.append(
                    {
                        "date": r["date"],
                        "cluster_id": r["cluster_id"],
                        "min_price": float(r["min_price"]) if r["min_price"] is not None else None,
                        "max_price": float(r["max_price"]) if r["max_price"] is not None else None,
                        "avg_price": float(r["avg_price"]) if r["avg_price"] is not None else None,
                    }
                )
            return out
