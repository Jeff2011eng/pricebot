from __future__ import annotations

import concurrent.futures as cf
import os
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from pricebot.core.clean import clean_products
from pricebot.core.dedupe import dedupe_and_cluster
from pricebot.core.models import Product
from pricebot.core.score import score_and_tag
from pricebot.providers.onebound_gateway import OneboundGatewayClient
from pricebot.providers.onebound_provider import OneboundProvider
from pricebot.report.export import write_csv, write_json
from pricebot.report.html_report import render_report_html
from pricebot.store.sqlite import SqliteStore


@dataclass(frozen=True)
class PipelineConfig:
    platforms: list[str]
    out_dir: str
    limit: int = 60
    db_path: str = "pricebot.db"
    jaccard_threshold: float = 0.55
    w_price: float = 0.5
    w_sales: float = 0.3
    w_rating: float = 0.2
    start_price: Optional[float] = None
    end_price: Optional[float] = None
    sort: Optional[str] = None
    shop_type_filter: Optional[str] = None
    min_discount: Optional[float] = None
    location_filter: Optional[str] = None


def _enrich_one(args: tuple) -> Product:
    """Fetch detail for one product (runs in its own thread)."""
    api_key, base_url, platform, product = args
    client = OneboundGatewayClient(api_key=api_key, base_url=base_url)
    try:
        provider = OneboundProvider(client=client, platform=platform)
        return provider.enrich_detail(product)
    finally:
        client.close()


def _apply_filters(products: list[Product], config: PipelineConfig) -> list[Product]:
    """Apply post-enrichment filters based on config."""
    out = products
    if config.shop_type_filter and config.shop_type_filter != "all":
        target = {"tmall": ["天猫"], "c_shop": ["淘宝"]}.get(config.shop_type_filter, [])
        if target:
            out = [p for p in out if p.shop_type in target]
    if config.min_discount is not None and config.min_discount > 0:
        out = [p for p in out if p.discount_rate is not None and p.discount_rate >= config.min_discount]
    if config.location_filter:
        out = [p for p in out if p.location and config.location_filter in p.location]
    return out


def run_pipeline(keyword: str, config: PipelineConfig) -> list[Product]:
    out_dir = Path(config.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    store = SqliteStore(config.db_path)
    store.init()

    run_id = store.create_run(keyword=keyword, platforms=config.platforms, limit=config.limit)
    try:
        raw_products: list[Product] = []
        with OneboundGatewayClient.from_env() as client:
            for platform in config.platforms:
                provider = OneboundProvider(client=client, platform=platform)
                raw_products.extend(
                    provider.search(
                        keyword,
                        limit=config.limit,
                        start_price=config.start_price,
                        end_price=config.end_price,
                        sort=config.sort,
                    )
                )

        products = clean_products(raw_products)
        products = dedupe_and_cluster(products, jaccard_threshold=config.jaccard_threshold)

        # fetch detail for all products with a raw_id
        api_key = os.environ.get("ONEBOUND_API_KEY", "")
        base_url = os.environ.get("ONEBOUND_BASE_URL", "https://onebound.vercel.app")
        to_enrich = [
            (api_key, base_url, p.platform, p)
            for p in products
            if p.raw_id
        ]
        if to_enrich:
            with cf.ThreadPoolExecutor(max_workers=8) as executor:
                enriched = list(executor.map(_enrich_one, to_enrich))
            enriched_map = {(p.platform, p.raw_id): p for p in enriched}
            products = [enriched_map.get((p.platform, p.raw_id), p) for p in products]
            time.sleep(0.5)  # cool-down after batch

        # compute discount_rate
        products = [
            replace(
                p,
                discount_rate=round((p.orginal_price - p.price) / p.orginal_price, 4),
            )
            if p.orginal_price and p.orginal_price > 0 and p.orginal_price > p.price
            else p
            for p in products
        ]

        # apply post-enrichment filters
        products = _apply_filters(products, config)

        products = score_and_tag(products, w_price=config.w_price, w_sales=config.w_sales, w_rating=config.w_rating)

        store.insert_products(run_id, products)

        write_json(products, out_dir / "products.json")
        write_csv(products, out_dir / "products.csv")

        trend_points = store.query_trend(keyword, days=30)
        html = render_report_html(keyword, products, trend_points)
        (out_dir / "report.html").write_text(html, encoding="utf-8")

        store.finish_run(run_id, status="success")
        return products
    except Exception as e:
        store.finish_run(run_id, status="error", error=str(e))
        raise
