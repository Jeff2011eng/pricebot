# PriceBot Report V2 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Upgrade `report.html` into a practical comparison dashboard with platform price distribution, TopN price comparison, multi-line cluster trends, and interactive table filters/sorts.

**Architecture:** Keep `render_report_html()` as the single entry point that injects serialized `products` and `trend_points` into a static HTML template. Implement all interactivity (filters/sorts/charts) with embedded vanilla JS + ECharts.

**Tech Stack:** Python (stdlib), ECharts CDN, existing `pricebot.report.html_report`.

---

### Task 1: Extend HTML template skeleton (containers + controls)

**Files:**
- Modify: `/Users/jeff/Desktop/python/pricebot/pricebot/report/templates/report.html`
- Test: `/Users/jeff/Desktop/python/pricebot/tests/test_report_html.py`

**Step 1: Write the failing test**

Update `tests/test_report_html.py` to require the new report structure:

```python
def test_report_v2_contains_sections():
    html = render_report_html(
        "耳机",
        products=[_p()],
        trend_points=[{"date": "2026-01-01", "cluster_id": "c1", "avg_price": 199.0, "min_price": 180.0, "max_price": 220.0}],
    )
    assert 'id="chart-dist"' in html
    assert 'id="chart-topn"' in html
    assert 'id="chart-trend"' in html
    assert 'id="filters"' in html
    assert 'data-pricebot' in html
```

**Step 2: Run test to verify it fails**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: FAIL (missing new containers/markers).

**Step 3: Write minimal implementation**

Modify template:
- Add containers: `chart-dist`, `chart-topn`, `chart-trend`
- Add filter controls wrapper `filters`
- Add a `<script type="application/json" id="data-pricebot">...</script>` marker the renderer can fill
- Keep table, but add columns: `score`, `cluster_id`

**Step 4: Run test to verify it passes**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: PASS.

---

### Task 2: Inject richer JSON payload in render_report_html

**Files:**
- Modify: `/Users/jeff/Desktop/python/pricebot/pricebot/report/html_report.py`
- Modify: `/Users/jeff/Desktop/python/pricebot/pricebot/report/templates/report.html`
- Test: `/Users/jeff/Desktop/python/pricebot/tests/test_report_html.py`

**Step 1: Write the failing test**

Add assertions that the embedded JSON contains key fields:

```python
assert '"products"' in html
assert '"trend_points"' in html
assert '"price"' in html
assert '"platform"' in html
assert '"value_tag"' in html
assert '"cluster_id"' in html
```

**Step 2: Run test to verify it fails**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: FAIL (payload not present).

**Step 3: Write minimal implementation**

In `render_report_html()`:
- Build `products_rows` (list of dict) with fields:
  - `title, platform, price, sales, score, value_tag, cluster_id, url`
- Pass through `trend_points` as provided by `SqliteStore.query_trend`
- Serialize into JSON and place into template `data-pricebot` script tag

**Step 4: Run test to verify it passes**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: PASS.

---

### Task 3: Implement client-side table sorting and filtering

**Files:**
- Modify: `/Users/jeff/Desktop/python/pricebot/pricebot/report/templates/report.html`
- Test: `/Users/jeff/Desktop/python/pricebot/tests/test_report_html.py`

**Step 1: Write the failing test**

Add assertions for UI controls:

```python
assert 'id="filter-platform"' in html
assert 'id="filter-recommend"' in html
assert 'id="sort-by"' in html
```

**Step 2: Run test to verify it fails**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: FAIL.

**Step 3: Write minimal implementation**

In template JS:
- Parse JSON from `#data-pricebot`
- Render platform options based on products
- Implement:
  - platform multi-select (comma-separated or checkbox list)
  - “only recommend” toggle (value_tag in {"推荐","性价比高"})
  - sort selector: price asc, sales desc, score desc
- Re-render tbody on any change

**Step 4: Run test to verify it passes**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: PASS.

---

### Task 4: Add charts A/B/C with ECharts and data transforms

**Files:**
- Modify: `/Users/jeff/Desktop/python/pricebot/pricebot/report/templates/report.html`
- Test: `/Users/jeff/Desktop/python/pricebot/tests/test_report_html.py`

**Step 1: Write the failing test**

Add assertions for chart init markers:

```python
assert "echarts.init" in html
assert "chartDist" in html
assert "chartTopN" in html
assert "chartTrend" in html
```

**Step 2: Run test to verify it fails**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: FAIL.

**Step 3: Write minimal implementation**

Implement in JS:
- Dist chart:
  - group prices by platform
  - compute quantiles (p10/p25/p50/p75/p90) in JS
  - render as custom series or multiple line/area bands + scatter
- TopN chart:
  - take filtered products, sort by price asc, slice N=20
  - render bar with platform color mapping
- Trend chart:
  - group trend_points by cluster_id
  - pick TopK clusters by product count (K=8)
  - build series lines with avg_price per date
- Update charts when filters change

**Step 4: Run test to verify it passes**

Run:

```bash
python3 -m pytest -q tests/test_report_html.py
```

Expected: PASS.

---

### Task 5: Run full test suite and do a manual smoke run

**Files:**
- None (verification only)

**Step 1: Run tests**

Run:

```bash
python3 -m pytest
```

Expected: PASS.

**Step 2: Manual smoke run**

Run:

```bash
pricebot run --keyword "耳机" --platform "taobao,1688" --limit 50 --out out --db pricebot.db
open out/report.html
```

Expected: Report shows 3 charts and interactive table controls.

---

## Execution Handoff

Plan complete and saved to `/Users/jeff/Desktop/python/pricebot/docs/plans/2026-06-03-pricebot-report-v2.md`. Two execution options:

1. **Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks
2. **Parallel Session (separate)** - New session uses superpowers:executing-plans to run tasks sequentially

Which approach?

