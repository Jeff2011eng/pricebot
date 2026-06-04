from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from pricebot.core.models import Product
from pricebot.core.normalize import normalize_title, tokenize


def _dedupe_key(p: Product) -> tuple[object, ...]:
    raw_id = p.raw_id.strip() if isinstance(p.raw_id, str) else None
    if raw_id:
        return (p.platform, raw_id)
    return (p.platform, normalize_title(p.title), p.shop_name, round(float(p.price), 2))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    union = len(a) + len(b) - inter
    return inter / union


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return
        if ra < rb:
            self.parent[rb] = ra
        else:
            self.parent[ra] = rb


def dedupe_and_cluster(products: Iterable[Product], jaccard_threshold: float = 0.55) -> list[Product]:
    seen: set[tuple[object, ...]] = set()
    deduped: list[Product] = []
    for p in products:
        k = _dedupe_key(p)
        if k in seen:
            continue
        seen.add(k)
        deduped.append(p)

    norm_titles = [normalize_title(p.title) for p in deduped]
    token_sets = [tokenize(t) for t in norm_titles]

    uf = _UnionFind(len(deduped))
    for i in range(len(deduped)):
        ti = token_sets[i]
        for j in range(i + 1, len(deduped)):
            if _jaccard(ti, token_sets[j]) >= jaccard_threshold:
                uf.union(i, j)

    root_to_cluster: dict[int, str] = {}
    next_id = 1
    out: list[Product] = []
    for i, p in enumerate(deduped):
        r = uf.find(i)
        cid = root_to_cluster.get(r)
        if cid is None:
            cid = f"c{next_id}"
            next_id += 1
            root_to_cluster[r] = cid
        out.append(replace(p, cluster_id=cid))
    return out

