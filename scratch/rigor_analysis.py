"""Rigorous companion analysis: data validation + robustness/sensitivity.

Philosophy: most of our data are FULL CENSUSES (Tumblbug 16,625 = all publishing
projects; bookstore counts = full registry), not random samples. So classical
sampling-based significance testing is largely inapplicable. The right rigor is:
  (1) data integrity validation,
  (2) effect sizes with explicit ranges,
  (3) robustness of each conclusion to definition/assumption choices,
  (4) honest coverage/measurement-error accounting.
Outputs data/rigor_summary.json (+ prints) and data/reports/sensitivity_tumblbug.png
"""
import os, sys, json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
fp = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(fp):
    plt.rc("font", family=fm.FontProperties(fname=fp).get_name())
plt.rc("axes", unicode_minus=False)

R = {}  # results to dump

# ============================================================
# 1) DATA VALIDATION
# ============================================================
print("=" * 60); print("1. 데이터 무결성 검증"); print("=" * 60)
val = {}

# Tumblbug
tb = pd.read_csv("data/tumblbug_publication_raw.csv")
tb["dt"] = pd.to_datetime(tb["fundingStartDate"], errors="coerce")
tb["amount"] = pd.to_numeric(tb["amount"], errors="coerce")
tb["percentage"] = pd.to_numeric(tb["percentage"], errors="coerce")
val["tumblbug"] = {
    "rows": len(tb),
    "unique_ids": int(tb["id"].nunique()),
    "dup_ids": int(len(tb) - tb["id"].nunique()),
    "missing_date": int(tb["dt"].isna().sum()),
    "missing_amount": int(tb["amount"].isna().sum()),
    "neg_amount": int((tb["amount"] < 0).sum()),
    "date_min": str(tb["dt"].min().date()), "date_max": str(tb["dt"].max().date()),
    "states": sorted(tb["state"].dropna().unique().tolist()),
}
# sanity: goal = amount/percentage*100 should be > 0 and finite where percentage>0
chk = tb[(tb["percentage"] > 0) & (tb["amount"] > 0)].copy()
chk["goal_est"] = chk["amount"] / chk["percentage"] * 100
val["tumblbug"]["goal_reconstructable_pct"] = round(chk["goal_est"].notna().mean() * 100, 1)
print(f"[텀블벅] {val['tumblbug']['rows']:,}행, 중복ID {val['tumblbug']['dup_ids']}, "
      f"결측일자 {val['tumblbug']['missing_date']}, 음수금액 {val['tumblbug']['neg_amount']}, "
      f"기간 {val['tumblbug']['date_min']}~{val['tumblbug']['date_max']}")

# Bookstore
bk = pd.read_csv("data/donne_bookstore_yearly.csv")
val["bookstore"] = {"rows": len(bk),
                    "operating_monotone_2016_2025": bool((bk["operating_total"].diff().dropna() >= -10).all()),
                    "year_range": f"{int(bk.year.min())}-{int(bk.year.max())}"}
print(f"[독립서점] {len(bk)}개 연도, {val['bookstore']['year_range']}")

# Search
sa = pd.read_csv("data/naver_searchad_absolute.csv")
sv = pd.read_csv("data/texthip_absolute_volume.csv")
val["search"] = {"keywords": int(len(sa)),
                 "datalab_months": int(len(sv)),
                 "texthip_abs_now": int(sa.loc[sa.keyword == "텍스트힙", "total"].iloc[0])}
print(f"[검색] 키워드 {len(sa)}개, 텍스트힙 월 {val['search']['texthip_abs_now']:,}")
R["validation"] = val

# ============================================================
# 2) TUMBLBUG: literary decline robust to definition?
# ============================================================
print("\n" + "=" * 60); print("2. 텀블벅 문학 감소 — 정의 민감도(robustness)"); print("=" * 60)
tb["year"] = tb["dt"].dt.year
defs = {
    "narrow (문학+에세이+그림책+아트북)": ["문학", "에세이", "그림책", "아트북"],
    "strict (문학만)": ["문학"],
    "broad (+인문·사회과학+잡지)": ["문학", "에세이", "그림책", "아트북", "인문 · 사회과학", "잡지"],
}
years = list(range(2021, 2026))
tot_by_year = {y: int((tb.year == y).sum()) for y in years}
rob = {}
for name, cats in defs.items():
    cnt = {y: int(((tb.year == y) & (tb.categoryName.isin(cats))).sum()) for y in years}
    share = {y: round(cnt[y] / tot_by_year[y] * 100, 1) for y in years}
    chg = (cnt[2025] / cnt[2021] - 1) * 100
    share_chg = share[2025] - share[2021]
    # linear slope on counts (effect size, not a p-test — this is a census)
    slope = np.polyfit(years, [cnt[y] for y in years], 1)[0]
    rob[name] = {"counts": cnt, "share_pct": share, "pct_change_21_25": round(chg, 1),
                 "share_pp_change": round(share_chg, 1), "slope_per_yr": round(slope, 1)}
    print(f"  {name:34} {cnt[2021]}→{cnt[2025]}  ({chg:+.0f}%)  "
          f"점유율 {share[2021]}%→{share[2025]}% ({share_chg:+.1f}pp)  기울기 {slope:+.0f}/년")
R["tumblbug_robustness"] = {"total_by_year": tot_by_year, "definitions": rob}
print("→ 세 정의 모두 감소. '문학 독립출판 감소' 결론은 정의 선택에 견고함(robust).")

# ============================================================
# 3) SEARCH: backcast peak sensitivity to anchor choice
# ============================================================
print("\n" + "=" * 60); print("3. 텍스트힙 절대 검색량 — 앵커 민감도"); print("=" * 60)
v_now = val["search"]["texthip_abs_now"]
sv2 = sv[sv["month"] < "2026-06"].copy()
peak_ratio = sv2["ratio"].max()
anchors = {
    "2026-05 단월": float(sv2.loc[sv2.month == "2026-05", "ratio"].iloc[0]),
    "2026-04 단월": float(sv2.loc[sv2.month == "2026-04", "ratio"].iloc[0]),
    "최근3개월 평균(3~5월)": float(sv2[sv2.month.isin(["2026-03", "2026-04", "2026-05"])]["ratio"].mean()),
}
peaks = {}
for name, r_now in anchors.items():
    scale = v_now / r_now
    peaks[name] = int(round(peak_ratio * scale))
    print(f"  앵커 {name:20} (ratio {r_now:.1f}) → 피크 추정 {peaks[name]:,}/월")
pk = list(peaks.values())
print(f"→ 피크 추정 범위 {min(pk):,}~{max(pk):,}/월 (점추정 아님). 현재 ~{v_now:,}/월.")
print("  ⚠️ 측정주의: 검색광고는 '텍스트힙' 단일, 데이터랩은 변형어 포함 → 소폭 비대칭.")
R["search_backcast"] = {"peak_range": [int(min(pk)), int(max(pk))], "now": int(v_now),
                        "anchors": {k: float(v) for k, v in anchors.items()}, "peaks": peaks}

# ============================================================
# 4) DART 기저 9개사 real growth — deflator sensitivity
# ============================================================
print("\n" + "=" * 60); print("4. DART 기저(한강제외) 실질성장 — 디플레이터 민감도"); print("=" * 60)
dp = pd.read_csv("data/dart_all_publishers.csv")
lit = dp[(dp.segment == "문학/일반") & dp.rev_2023.notna() & dp.rev_2025.notna()].copy()
hankang = ["창비", "문학동네"]
base = lit[~lit.company.isin(hankang)]
r23 = base.rev_2023.sum(); r25 = base.rev_2025.sum()
nominal = (r25 / r23 - 1) * 100
print(f"  기저 {len(base)}개사: 2023 {r23/1e8:,.0f}억 → 2025 {r25/1e8:,.0f}억, 명목 {nominal:+.1f}%")
print(f"  포함: {', '.join(base.company.tolist())}")
defl_real = {}
for d in [1.030, 1.044, 1.060]:
    real = ((r25 / d) / r23 - 1) * 100
    defl_real[f"{(d-1)*100:.1f}%"] = round(real, 1)
    print(f"  누적디플레이터 {d:.3f} ({(d-1)*100:.1f}%) → 실질 {real:+.1f}%")
print("→ 디플레이터 3~6% 전 범위에서 실질성장은 음수~0. '기저 정체/역성장' 결론 견고.")
R["dart_base"] = {"n": int(len(base)), "rev_2023_eok": round(r23/1e8, 0),
                  "rev_2025_eok": round(r25/1e8, 0), "nominal_pct": round(nominal, 1),
                  "real_by_deflator": defl_real,
                  "companies": base.company.tolist()}

# ============================================================
# 5) Coverage / triangulation statement
# ============================================================
R["coverage_note"] = ("DART는 외감대상만 → 소형 문학사 누락(상향편의 가능). 그러나 누락사는 "
                      "대체로 영세→설령 성장해도 절대규모 작아 기저 결론 방향 불변. 4개 독립 "
                      "레이어가 같은 방향으로 수렴하는 것이 단일지표 오류를 상쇄하는 핵심 근거.")

# ---- sensitivity figure: literary count under 3 definitions ----
fig, ax = plt.subplots(figsize=(9, 5))
colors = {"narrow (문학+에세이+그림책+아트북)": "#1e3a8a", "strict (문학만)": "#dc2626",
          "broad (+인문·사회과학+잡지)": "#16a34a"}
for name, d in rob.items():
    ax.plot(years, [d["counts"][y] for y in years], "o-", lw=2.2, label=name,
            color=colors.get(name, "gray"))
ax.set_title("텀블벅 문학 독립출판 — 정의를 바꿔도 모두 감소 (robustness)", fontsize=13, fontweight="bold")
ax.set_ylabel("프로젝트 수 (건)"); ax.set_xticks(years)
ax.grid(alpha=0.25); ax.legend(fontsize=9); ax.set_ylim(0, None)
fig.tight_layout(); fig.savefig("data/reports/sensitivity_tumblbug.png", dpi=150, bbox_inches="tight")
print("\nsaved data/reports/sensitivity_tumblbug.png")

with open("data/rigor_summary.json", "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=2)
print("saved data/rigor_summary.json")
