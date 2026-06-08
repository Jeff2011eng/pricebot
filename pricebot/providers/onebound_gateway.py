from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import httpx


class OneboundGatewayError(RuntimeError):
    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class OneboundUnauthorizedError(OneboundGatewayError):
    pass


class OneboundPaymentRequiredError(OneboundGatewayError):
    pass


class OneboundForbiddenError(OneboundGatewayError):
    pass


class OneboundRateLimitError(OneboundGatewayError):
    pass


class OneboundServerError(OneboundGatewayError):
    pass


def coerce_items(items: Any) -> list[Any]:
    if items is None:
        return []
    if isinstance(items, list):
        return items
    if isinstance(items, dict):
        inner = items.get("item")
        if isinstance(inner, list):
            return inner
    raise ValueError("Unsupported items shape")


def _extract_error_detail(response: httpx.Response) -> Optional[str]:
    try:
        data = response.json()
    except Exception:
        text = response.text.strip() if response.text else ""
        return text[:500] if text else None
    if not isinstance(data, dict):
        return None
    reason = data.get("reason") or data.get("message") or data.get("error") or data.get("msg")
    code = data.get("error_code") or data.get("code")
    if code and reason:
        return f"{code} {reason}"
    if reason:
        return str(reason)
    if code:
        return str(code)
    return None


@dataclass
class OneboundGatewayClient:
    api_key: str
    base_url: str
    timeout_s: float = 20.0
    max_retries: int = 2
    _client: httpx.Client = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout_s,
            headers={"Authorization": f"Bearer {self.api_key}"},
        )

    @classmethod
    def from_env(cls) -> OneboundGatewayClient:
        api_key = os.getenv("ONEBOUND_API_KEY")
        if not api_key:
            raise ValueError("ONEBOUND_API_KEY is required")
        base_url = os.getenv("ONEBOUND_BASE_URL") or "https://onebound.vercel.app"
        return cls(api_key=api_key, base_url=base_url)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> OneboundGatewayClient:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def _raise_for_status(self, response: httpx.Response) -> None:
        status = response.status_code
        detail = _extract_error_detail(response)
        suffix = f": {detail}" if detail else ""
        if status == 401:
            raise OneboundUnauthorizedError(f"Unauthorized{suffix}", status_code=status)
        if status == 402:
            raise OneboundPaymentRequiredError(f"Payment required{suffix}", status_code=status)
        if status == 403:
            raise OneboundForbiddenError(f"Forbidden{suffix}", status_code=status)
        if status == 429:
            raise OneboundRateLimitError(f"Rate limited{suffix}", status_code=status)
        if 500 <= status:
            raise OneboundServerError(f"Server error{suffix}", status_code=status)
        response.raise_for_status()

    def _get(self, path: str, *, params: Optional[Dict[str, Any]] = None) -> dict[str, Any]:
        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.get(path, params=params)
                self._raise_for_status(response)
                data = response.json()
                if isinstance(data, dict):
                    return data
                raise ValueError("Unexpected response shape")
            except (OneboundRateLimitError, OneboundServerError) as e:
                last_error = e
                if attempt >= self.max_retries:
                    raise
                time.sleep(0.8 * (2**attempt))
            except httpx.TimeoutException as e:
                last_error = e
                if attempt >= self.max_retries:
                    raise OneboundServerError("Client timeout", status_code=None) from e
                time.sleep(0.8 * (2**attempt))
            except httpx.RequestError as e:
                last_error = e
                if attempt >= self.max_retries:
                    raise OneboundServerError("Request error", status_code=None) from e
                time.sleep(0.8 * (2**attempt))
        raise OneboundServerError(str(last_error) if last_error else "Unknown error", status_code=None)

    def taobao_item_search(
        self,
        *,
        q: str,
        page: Optional[int] = None,
        page_size: Optional[int] = None,
        sort: Optional[str] = None,
        cat: Optional[str] = None,
        start_price: Optional[float] = None,
        end_price: Optional[float] = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"q": q}
        if page is not None:
            params["page"] = page
        if page_size is not None:
            params["page_size"] = page_size
        if sort is not None:
            params["sort"] = sort
        if cat is not None:
            params["cat"] = cat
        if start_price is not None:
            params["start_price"] = start_price
        if end_price is not None:
            params["end_price"] = end_price
        return self._get("/v1/taobao/item-search", params=params)

    def taobao_item_detail(
        self,
        *,
        num_iid: str,
        is_promotion: Optional[bool] = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"num_iid": num_iid}
        if is_promotion is not None:
            params["is_promotion"] = int(bool(is_promotion))
        return self._get("/v1/taobao/item-detail", params=params)

    def alibaba_1688_item_search(
        self,
        *,
        q: str,
        page: Optional[int] = None,
        page_size: Optional[int] = None,
        sort: Optional[str] = None,
        cat: Optional[str] = None,
        start_price: Optional[float] = None,
        end_price: Optional[float] = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"q": q}
        if page is not None:
            params["page"] = page
        if page_size is not None:
            params["page_size"] = page_size
        if sort is not None:
            params["sort"] = sort
        if cat is not None:
            params["cat"] = cat
        if start_price is not None:
            params["start_price"] = start_price
        if end_price is not None:
            params["end_price"] = end_price
        return self._get("/v1/1688/item-search", params=params)

    def alibaba_1688_item_detail(
        self,
        *,
        num_iid: str,
        sales_data: Optional[bool] = None,
        agent: Optional[str] = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"num_iid": num_iid}
        if sales_data is not None:
            params["sales_data"] = int(bool(sales_data))
        if agent is not None:
            params["agent"] = agent
        return self._get("/v1/1688/item-detail", params=params)
