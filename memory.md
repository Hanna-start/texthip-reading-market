# Project Memory: Book Market & Text-Hip Trend Analysis

Persistent record of the book-market analysis: hypotheses, data sources, extraction
methods, and — importantly — the **limitations** that bound how strongly each finding
can be stated. (Revised to remove overclaiming; observational study, not causal proof.)

---

## 🎯 Headline Conclusion (most important takeaway)
**Text-hip was a brief discourse fad, NOT a reading-market revival.** The data does not
support "reading market recovered/grew":
- ① 텍스트힙 search peaked 2024-08 then collapsed to ~0.1 (classic bell-curve fad).
- ② 일반 독서 ('독서/책읽기') search is in **secular decline**: yearly avg 0.84 (2020) →
  0.50 (2024) → 0.26 (2026) — no rebound during the text-hip window.
- ③ 서적출판 production index is **flat** (~100 for 6 yrs; 2025 = 103.8 ≈ 2022–23 level).

- ④ **Listed publishers' actual revenue fell** (DART audited financials, strongest evidence):
  traditional book/education publishers' combined revenue **−8.1%** 2023→2025 (웅진씽크빅 −10%,
  예림당 −50%, NE능률 −21%); the only growth is webtoon/webnovel digital IP (디앤씨미디어 +42%,
  키다리스튜디오 +27%; group +14.7%). Traditional publishers also destocked inventory
  (웅진 −26%, NE능률 −52%). → the reading-market revival is absent in corporate ground truth.

So the report's positive signals (post-Nobel literary share, text-hip search peak) are
consistent with **momentary buzz at a point in time**, but cannot be extended to a claim
that the reading market was revived. See `data/reports/reality_check.png`
(`scratch/plot_reality_check.py`) and `data/reports/dart_publisher_financials.png`
(`scratch/fetch_dart_financials.py` → `data/dart_publisher_financials.csv`,
`scratch/plot_dart_financials.py`).

---

## 📌 Project Overview
Goal: observe the recent book-market landscape, examine the "Text-Hip (텍스트힙)"
phenomenon, and look at how it lines up in time with macro events (late-2024 political
events, Han Kang's Oct-2024 Nobel Prize). **Core evidence = KOSIS production indices (L1)
+ Naver search interest (L3).** Aladdin bestseller data (L2) is **demoted to supplementary
reference only** (top-100 sample, opaque salesPoint, list-presence shares — too limited to
be load-bearing). Findings are **correlational/observational**; no control group, so we
describe consistency and timing, not proven causation.

---

## 🛠️ Data Methods, Findings & Limitations

### 1. Macro Industry (KOSIS Open API) — L1
- **Source:** KOSIS "Service Industry Trends Survey" table `DT_1KC2020`, codes
  Book Publishing `J5811`, Movie Theaters `J5914`, Arts/Creative `R90`, Total `T`.
- **Finding:** Book-publishing production fell sharply around 2024-11/12. The raw index
  has a strong December seasonal spike every year, so we read it **year-over-year (YoY)**:
  2024-12 = **−24.9% YoY**, 2024-11 = −12.4% YoY — the two deepest troughs in the 2020+ series.
- **Sector selectivity (corrected):** The drop was **NOT cultural-sector-wide.** 2024-12 YoY:
  서적출판 **−24.9%**, 영화관(J5914) **−24.3%** (both plunged together), but 창작·예술(R90)
  **−1.4%** (essentially flat), and 전체 서비스업 **+3.1%**. So the earlier "all cultural
  sectors fell together" framing is wrong — only publishing + cinema contracted (both tied
  to year-end discretionary outings/spend). The broad "political shock suppressed all
  cultural consumption" reading is **not supported**.
- **Limitation:** Sector seasonality differs and there is no counterfactual, so the link to
  specific political events is a **time-coincidence inference**, not a proven cause.
  Plots: `scratch/plot_kosis_yoy.py` → `l1_book_yoy.png`; `scratch/plot_culture_comparison.py`
  → `l4_culture_vs_total.png` (now a YoY 4-sector panel).

### 2. Retail Bestseller Composition (Aladdin TTB API) — L2 · DEMOTED TO SUPPLEMENTARY
> **Status:** Aladdin L2 is **reference-only**, removed from the main report's conclusions
> (top-100 sample, opaque salesPoint, list-presence shares). The findings below are kept
> for context but are **not load-bearing**. In `book_market_report.html` they live in a
> clearly-labeled "보조 참고" section; detail lives in `aladin_*.html` (banner-marked).
- **Source:** Aladdin TTB Bestseller lists. 36 months of weekly Top-100 cached in
  `data/raw/l2_aladdin_weekly_raw.csv`.
- **Category finding (corrected):** Keeping categories **separate** (not bundled),
  소설/시/희곡 (fiction/poetry) share rose from ~16.7% (2023 H2 avg) to ~23.9% (2025+ avg),
  while 경제/자기계발 fell ~19.3% → ~13.0%. 에세이 (~7–8%) and 만화/라이트노벨 (~12–13%)
  are tracked **separately and are NOT counted as "text-hip literature."**
  - ⚠️ The earlier "literature stayed above 40% even excluding Han Kang" claim came from
    **bundling 소설+에세이+만화/라이트노벨** into one bucket. That bundling is dropped.
  - **Han Kang isolation:** removing books authored by '한강' and recomputing, the
    Nov-2024 fiction share drops from 23.4% to 14.3% (much of that spike was Nobel-driven);
    by 2025-05 the excl-Han-Kang share (19.3%) sits modestly above the 2023 baseline (~16%).
    So a mild upward fiction trend is **consistent with** a real preference shift, but the
    Nobel effect is large and not fully separable.
- **Popularity finding:** Top-100 weekly `salesPoint` sum rose ~3.8× (1.67M→6.44M, 2023→2026).
  - ⚠️ `salesPoint` is Aladdin's **cumulative/weighted popularity score, NOT sales volume
    or revenue.** Do not read "3.8× sales." Treat it as a relative-attention proxy only.
- **Sample limits:** Aladdin bestsellers only; categories use Aladdin's 2nd-level taxonomy.
- **Script:** `scratch/analyze_categories_v2.py` (reads raw CSV, no API) regenerates
  `aladin_trend_report.html` + `aladin_texthip_report.html` and both plots.
  Older `analyze_texthip_real.py` / `analyze_aladin_trends.py` are **deprecated** (4 live
  snapshots + bundled categories).

### 3. Demographic Search Interest (Naver DataLab API) — L3
- **Source:** Naver DataLab search trend for "텍스트힙" with gender/age filters
  (20s F, 20s M, 30s F, Total).
- **Finding:** 20s-female shows the most well-defined single bell-curve peak in
  late-2024~early-2025; other cohorts look more scattered.
- **Limitation (important):** DataLab normalizes **each group to its own max=100**, so
  **absolute cross-group comparison is impossible** — only curve shape and peak timing are
  comparable. Low-volume groups (e.g. 20s male) are noisy by construction; noise is not
  proof of "no involvement." Search interest also need not equal reading/buying behavior.
  Therefore we say the trend is **most clearly observed among 20s women**, not "20s women
  proven to dominate."

---

## 📂 Generated Reports & Visualizations
- `book_market_report.html` — main dashboard (L1 index + L1 YoY + L2 salesPoint + L3 search).
- `aladin_trend_report.html` / `aladin_texthip_report.html` — category trend (separated)
  and Han-Kang-isolated fiction share (from `analyze_categories_v2.py`).
- `naver_demographic_report.html` — demographic shape comparison (with method caveats).
- Plots in `data/reports/`: `aladin_category_trend.png`, `texthip_filtered_trend.png`,
  `l1_book_yoy.png`, `l2_sales_point_trends.png`, `l4_culture_vs_total.png`, etc.

---

## 🔐 Credentials
API keys are no longer hardcoded. They load from environment variables or the
git-ignored `.secrets.env` via `credentials.py`. See `api_credentials.md` for non-secret
reference (table IDs, code maps). Rotate keys if they were ever committed.

---

## ⚙️ How to Re-run
- `python scratch/analyze_categories_v2.py` — L2 category + Han-Kang isolation (offline, raw CSV).
- `python scratch/plot_kosis_yoy.py` — L1 book-publishing YoY (offline, cached L1).
- `python scratch/calculate_sales_points.py` — L2 salesPoint trend (offline, raw CSV).
- `python scratch/plot_culture_comparison.py` — L1 culture-vs-total (needs KOSIS API).
- `python scratch/analyze_texthip_demographics.py` — L3 demographics (needs Naver API).
- `python src/data_collector.py` — full re-pull of L1/L2/L3 (needs all APIs).
- `python scratch/fetch_dart_financials.py` — L0 listed-publisher financials (revenue/inventory)
  from DART → `data/dart_publisher_financials.csv` (needs DART_API_KEY).
- `python scratch/plot_dart_financials.py` — chart from the cached DART CSV (offline).
- `python scratch/fetch_dart_literary_financials.py` — 김영사·민음사·문학동네 from 감사보고서
  → `data/dart_literary_financials.csv` (parses document.xml audit reports).
- `python scratch/fetch_all_publishers.py` — ~36 representative publishers (listed via
  structured API, non-listed via 감사보고서 parsing) ranked by revenue
  → `data/dart_all_publishers.csv`; `scratch/plot_all_publishers.py` → ranked chart.
  Parser note: cells are `<TE>` or `<TD>`; skip footnote/주석 number columns (<1백만원);
  prefer 별도(sep) audit report, fall back to 연결(con). NOT retrievable (not 외감/parse):
  열린책들, 쌤앤파커스, 해냄출판사, 사계절출판사, 영진닷컴, 두란노, 교원; 미래엔 name-collides (dropped).
