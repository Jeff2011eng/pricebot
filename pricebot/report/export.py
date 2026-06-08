from __future__ import annotations

import csv
import io
import json
from dataclasses import is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, TextIO, Union


DEFAULT_FIELDS = (
    "title", "platform", "price", "orginal_price", "discount_rate",
    "sales", "value_tag", "shop_name", "brand", "location", "url",
)


def _get_value(obj: Any, key: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, Mapping):
        return obj.get(key)
    if is_dataclass(obj):
        return getattr(obj, key, None)
    return getattr(obj, key, None)


def _normalize_value(v: Any) -> Any:
    if isinstance(v, datetime):
        return v.isoformat()
    return v


def to_rows(products: Iterable[Any], fields: Optional[Iterable[str]] = None) -> list[dict[str, Any]]:
    f = tuple(fields) if fields is not None else DEFAULT_FIELDS
    rows: list[dict[str, Any]] = []
    for p in products:
        row: dict[str, Any] = {}
        for k in f:
            row[k] = _normalize_value(_get_value(p, k))
        rows.append(row)
    return rows


def _open_text_file(file: Union[str, Path], mode: str) -> TextIO:
    return open(Path(file), mode, encoding="utf-8", newline="")


def write_json(
    products: Iterable[Any],
    file: Union[str, Path, TextIO],
    fields: Optional[Iterable[str]] = None,
    ensure_ascii: bool = False,
    indent: int = 2,
) -> None:
    rows = to_rows(products, fields=fields)
    if isinstance(file, (str, Path)):
        with _open_text_file(file, "w") as f:
            json.dump(rows, f, ensure_ascii=ensure_ascii, indent=indent)
        return
    json.dump(rows, file, ensure_ascii=ensure_ascii, indent=indent)


def write_csv(
    products: Iterable[Any],
    file: Union[str, Path, TextIO],
    fields: Optional[Iterable[str]] = None,
) -> None:
    f = tuple(fields) if fields is not None else DEFAULT_FIELDS
    rows = to_rows(products, fields=f)
    if isinstance(file, (str, Path)):
        with _open_text_file(file, "w") as out:
            _write_csv_to_fp(out, rows, fieldnames=f)
        return
    if isinstance(file, io.TextIOBase):
        _write_csv_to_fp(file, rows, fieldnames=f)
        return
    _write_csv_to_fp(file, rows, fieldnames=f)


def _write_csv_to_fp(fp: TextIO, rows: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    writer = csv.DictWriter(fp, fieldnames=list(fieldnames), extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
