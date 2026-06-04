import pytest

from pricebot.providers.onebound_gateway import OneboundGatewayClient, coerce_items


def test_requires_api_key(monkeypatch):
    monkeypatch.delenv("ONEBOUND_API_KEY", raising=False)
    with pytest.raises(ValueError):
        OneboundGatewayClient.from_env()


def test_base_url_default(monkeypatch):
    monkeypatch.setenv("ONEBOUND_API_KEY", "ak_test")
    monkeypatch.delenv("ONEBOUND_BASE_URL", raising=False)
    c = OneboundGatewayClient.from_env()
    assert c.base_url == "https://onebound.vercel.app"
    c.close()


def test_base_url_from_env(monkeypatch):
    monkeypatch.setenv("ONEBOUND_API_KEY", "ak_test")
    monkeypatch.setenv("ONEBOUND_BASE_URL", "https://example.com")
    c = OneboundGatewayClient.from_env()
    assert c.base_url == "https://example.com"
    c.close()


def test_coerce_items_accepts_list():
    assert coerce_items([{"a": 1}]) == [{"a": 1}]


def test_coerce_items_accepts_dict_item():
    assert coerce_items({"item": [{"a": 1}]}) == [{"a": 1}]

