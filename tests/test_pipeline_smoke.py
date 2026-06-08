from __future__ import annotations

from pricebot.core.pipeline import PipelineConfig, run_pipeline


def test_pipeline_smoke_creates_outputs_and_returns_products(tmp_path, monkeypatch):
    db_path = tmp_path / "pricebot.db"
    out_dir = tmp_path / "out"

    class FakeClient:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return None

        def taobao_item_search(self, *, q: str, page: int | None = None, page_size: int | None = None, sort=None, cat=None, start_price=None, end_price=None):
            if page and page > 1:
                return {"items": []}
            return {
                "items": [
                    {"title": f"{q}-tb", "price": "12.34", "sales": "100", "pic_url": "u", "num_iid": "1"},
                ]
            }

        def alibaba_1688_item_search(
            self, *, q: str, page: int | None = None, page_size: int | None = None, sort=None, cat=None, start_price=None, end_price=None
        ):
            if page and page > 1:
                return {"items": []}
            return {
                "items": [
                    {"title": f"{q}-1688", "price": 9.9, "sales": "200", "pic_url": "u", "num_iid": "2"},
                ]
            }

        def taobao_item_detail(self, *, num_iid: str, is_promotion: bool | None = None):
            return {"item": {"sales": "100", "location": "广东深圳", "brand": "测试品牌", "shop_type": "C", "favcount": "42", "express_fee": "0.00"}}

        def alibaba_1688_item_detail(self, *, num_iid: str, sales_data: bool | None = None, agent: str | None = None):
            return {"item": {"sales": "200", "min_num": "2", "express_fee": "5.00"}}

    from pricebot.core import pipeline as pipeline_mod

    monkeypatch.setattr(pipeline_mod.OneboundGatewayClient, "from_env", classmethod(lambda cls: FakeClient()))

    products = run_pipeline(
        "kw",
        PipelineConfig(
            platforms=["taobao", "1688"],
            limit=2,
            out_dir=str(out_dir),
            db_path=str(db_path),
        ),
    )

    assert products
    assert (out_dir / "products.json").exists()
    assert (out_dir / "products.csv").exists()
    assert (out_dir / "report.html").exists()

