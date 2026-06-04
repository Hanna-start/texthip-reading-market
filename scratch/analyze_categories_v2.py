"""L2 category analysis (v2) — reproducible from the cached raw CSV.

Improvements over the original scripts:
  * Reads the 36-month cached raw bestseller file instead of 4 live API snapshots
    (no API calls, full time series, far larger sample).
  * Keeps 소설/시/희곡, 에세이, 만화/라이트노벨 as SEPARATE categories.
    The original bundled all three into one "순수 텍스트힙" bucket, which inflated
    the headline literary share to ~40%. The defensible literary signal is
    소설/시/희곡 alone (~16% -> ~25%); 만화/라이트노벨 is shown but NOT counted as
    "text-hip literature".
  * Honest framing: share = list presence (%), NOT sales volume.
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# Font setup for Windows
FONT_PATH = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT_PATH):
    plt.rc("font", family=fm.FontProperties(fname=FONT_PATH).get_name())
plt.rc("axes", unicode_minus=False)

DATA_DIR = "data"
RAW_PATH = os.path.join(DATA_DIR, "raw", "l2_aladdin_weekly_raw.csv")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


def map_group(cat):
    """Non-overlapping, transparent category grouping."""
    if not isinstance(cat, str):
        return "기타"
    if "소설/시/희곡" in cat:
        return "소설/시/희곡 (문학)"
    if "에세이" in cat:
        return "에세이"
    if "만화" in cat or "라이트노벨" in cat:
        return "만화/라이트노벨"
    if "경제경영" in cat or "자기계발" in cat:
        return "경제/자기계발"
    if any(k in cat for k in ("인문", "역사", "사회과학", "과학")):
        return "인문/교양"
    if any(k in cat for k in ("수험서", "자격증", "외국어", "대학교재", "컴퓨터", "모바일")):
        return "수험서/학습"
    if any(k in cat for k in ("어린이", "유아", "청소년")):
        return "아동/청소년"
    return "기타"


GROUP_ORDER = [
    "소설/시/희곡 (문학)",
    "에세이",
    "만화/라이트노벨",
    "경제/자기계발",
    "인문/교양",
    "수험서/학습",
    "아동/청소년",
    "기타",
]
COLORS = {
    "소설/시/희곡 (문학)": "#db2777",  # pink-600 — the literary core
    "에세이": "#f9a8d4",            # pink-300
    "만화/라이트노벨": "#fdba74",     # orange-300 (separate, NOT literary)
    "경제/자기계발": "#3b82f6",
    "인문/교양": "#10b981",
    "수험서/학습": "#6b7280",
    "아동/청소년": "#f59e0b",
    "기타": "#d1d5db",
}


def monthly_share(df):
    """Share (%) of each group among that month's Top-100 entries (weeks pooled)."""
    df = df.copy()
    df["group"] = df["main_category"].map(map_group)
    df["date"] = pd.to_datetime(
        df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2) + "-01"
    )
    counts = df.groupby(["date", "group"]).size().rename("count").reset_index()
    totals = df.groupby("date").size().rename("total")
    counts = counts.join(totals, on="date")
    counts["share"] = counts["count"] / counts["total"] * 100.0
    pivot = counts.pivot(index="date", columns="group", values="share").fillna(0.0)
    for g in GROUP_ORDER:
        if g not in pivot.columns:
            pivot[g] = 0.0
    return pivot[GROUP_ORDER].sort_index()


def main():
    df = pd.read_csv(RAW_PATH, encoding="utf-8-sig")

    # ---- (A) Full monthly category-share series, categories kept separate ----
    pivot = monthly_share(df)

    fig, ax = plt.subplots(figsize=(14, 7))
    ax.stackplot(
        pivot.index,
        [pivot[g].values for g in GROUP_ORDER],
        labels=GROUP_ORDER,
        colors=[COLORS[g] for g in GROUP_ORDER],
        alpha=0.9,
    )
    ax.set_title(
        "알라딘 베스트셀러 Top 100 카테고리 점유율 월별 추이 (2023.06~2026.05)\n"
        "※ 점유율 = 베스트셀러 목록 내 비중(list presence)이며 판매량이 아님",
        fontsize=14, fontweight="bold", pad=14,
    )
    ax.set_xlabel("연도-월", fontsize=11)
    ax.set_ylabel("점유율 (%)", fontsize=11)
    ax.set_ylim(0, 100)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=10, title="카테고리")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "aladin_category_trend.png"), dpi=200)
    plt.close(fig)

    # ---- (B) 소설/시/희곡 share: all books vs Han-Kang-excluded ----
    df_ex = df[~df["author"].fillna("").str.contains("한강")]
    s_all = monthly_share(df)["소설/시/희곡 (문학)"]
    s_ex = monthly_share(df_ex)["소설/시/희곡 (문학)"]

    fig, ax = plt.subplots(figsize=(14, 6))
    ax.plot(s_all.index, s_all.values, color="#db2777", lw=2.5, marker="o",
            ms=3, label="소설/시/희곡 점유율 (전체)")
    ax.plot(s_ex.index, s_ex.values, color="#6b7280", lw=2, ls="--", marker="s",
            ms=3, label="소설/시/희곡 점유율 ('한강' 저자 제외)")
    ax.axvline(pd.Timestamp("2024-10-01"), color="orange", ls=":", lw=2,
               alpha=0.8, label="2024-10 한강 노벨상")
    ax.set_title(
        "소설/시/희곡 단독 점유율 추이 — '한강' 효과 분리\n"
        "※ 에세이·만화/라이트노벨은 별도 카테고리로 분리했으며 합산하지 않음",
        fontsize=14, fontweight="bold", pad=14,
    )
    ax.set_xlabel("연도-월", fontsize=11)
    ax.set_ylabel("Top 100 내 점유율 (%)", fontsize=11)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "texthip_filtered_trend.png"), dpi=200)
    plt.close(fig)

    # ---- Snapshot table for 4 reference periods (raw vs Han-Kang-excluded) ----
    ref_periods = [("2023-08", "23년 8월 (평시)"),
                   ("2024-08", "24년 8월 (노벨상 직전)"),
                   ("2024-11", "24년 11월 (노벨상 직후)"),
                   ("2025-05", "25년 5월")]
    snap = []
    p_all, p_ex = monthly_share(df), monthly_share(df_ex)
    for ym, label in ref_periods:
        ts = pd.Timestamp(ym + "-01")
        row = {"period": label}
        for g in ["소설/시/희곡 (문학)", "에세이", "만화/라이트노벨", "경제/자기계발"]:
            row[g] = round(float(p_all.loc[ts, g]), 1) if ts in p_all.index else 0.0
        row["소설 (한강제외)"] = round(float(p_ex.loc[ts, "소설/시/희곡 (문학)"]), 1) if ts in p_ex.index else 0.0
        snap.append(row)
    snap_df = pd.DataFrame(snap)
    snap_df.to_csv(os.path.join(REPORTS_DIR, "category_snapshot_v2.csv"),
                   index=False, encoding="utf-8-sig")

    # Latest full-period averages for narrative
    recent = pivot.loc[pivot.index >= "2025-01-01"].mean()
    base = pivot.loc[(pivot.index >= "2023-06-01") & (pivot.index < "2024-01-01")].mean()

    print("=== 2023 H2 avg vs 2025+ avg (share %) ===")
    for g in GROUP_ORDER:
        print(f"  {g:18s} {base[g]:5.1f}  ->  {recent[g]:5.1f}")
    print("\nSnapshot table:")
    print(snap_df.to_string(index=False))

    _write_reports(pivot, snap_df, base, recent, s_all, s_ex)


def _write_reports(pivot, snap_df, base, recent, s_all, s_ex):
    lit_base, lit_now = base["소설/시/희곡 (문학)"], recent["소설/시/희곡 (문학)"]
    ess_now = recent["에세이"]
    man_now = recent["만화/라이트노벨"]
    eco_base, eco_now = base["경제/자기계발"], recent["경제/자기계발"]

    # --- Report 1: aladin_trend_report.html ---
    rows_html = ""
    for _, r in snap_df.iterrows():
        rows_html += f"""
            <tr>
              <td class="period">{r['period']}</td>
              <td class="num lit">{r['소설/시/희곡 (문학)']}%</td>
              <td class="num">{r['에세이']}%</td>
              <td class="num">{r['만화/라이트노벨']}%</td>
              <td class="num">{r['경제/자기계발']}%</td>
              <td class="num excl">{r['소설 (한강제외)']}%</td>
            </tr>"""

    html1 = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>알라딘 베스트셀러 카테고리 트렌드 (v2)</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
<style>
  body{{font-family:'Noto Sans KR',sans-serif;background:#f8fafc;color:#1e293b;padding:40px 20px;line-height:1.6;}}
  .container{{max-width:1100px;margin:0 auto;}}
  header{{text-align:center;margin-bottom:40px;}}
  h1{{font-size:2.2rem;color:#db2777;font-weight:900;margin-bottom:8px;}}
  .subtitle{{color:#64748b;}}
  .card{{background:#fff;border-radius:16px;padding:30px;margin-bottom:32px;box-shadow:0 4px 6px -1px rgba(0,0,0,.05);border:1px solid #e2e8f0;}}
  .card h2{{font-size:1.4rem;border-bottom:2px solid #db2777;padding-bottom:8px;margin-bottom:16px;display:inline-block;}}
  .chart-img{{width:100%;border-radius:8px;border:1px solid #e2e8f0;margin-top:14px;}}
  .note{{background:#fff7ed;border-left:4px solid #f59e0b;padding:12px 16px;border-radius:0 8px 8px 0;font-size:.92rem;color:#7c2d12;margin-top:14px;}}
  table{{width:100%;border-collapse:collapse;font-size:.92rem;margin-top:10px;}}
  th,td{{padding:9px 8px;border-bottom:1px solid #f1f5f9;text-align:center;}}
  th{{background:#fdf2f8;color:#9d174d;font-weight:700;}}
  td.period{{text-align:left;font-weight:600;}}
  td.num{{font-variant-numeric:tabular-nums;}}
  td.lit{{color:#db2777;font-weight:700;}}
  td.excl{{color:#64748b;}}
</style></head><body>
<div class="container">
  <header>
    <h1>알라딘 베스트셀러 카테고리 트렌드</h1>
    <p class="subtitle">36개월(2023.06~2026.05) 캐시 데이터 기반 · 카테고리 분리 집계 (v2)</p>
  </header>

  <div class="note" style="margin-bottom:28px;">⚠️ <strong>보조 참고 자료</strong>: 알라딘 베스트셀러(L2)는 표본이 상위권에 한정되고 점유율은 '목록 내 비중'일 뿐이라, 메인 보고서의 <strong>핵심 결론 근거에서는 제외</strong>되었습니다. 추세 참고용으로만 활용하세요. 핵심 근거는 KOSIS(L1)·네이버 검색(L3)입니다.</div>

  <div class="card">
    <h2>1. 카테고리별 점유율 월별 추이</h2>
    <p>베스트셀러 Top 100 내 각 카테고리의 <strong>비중(list presence)</strong>을 월별로 추적했습니다.
    <strong>소설/시/희곡(문학)</strong>은 2023년 하반기 평균 약 {lit_base:.0f}%에서 2025년 이후 약 {lit_now:.0f}%로 상승하는
    <strong>일관된 흐름</strong>을 보입니다. 같은 기간 <strong>경제/자기계발</strong>은 약 {eco_base:.0f}% → {eco_now:.0f}%로 축소되었습니다.</p>
    <img class="chart-img" src="data/reports/aladin_category_trend.png" alt="카테고리 점유율 추이">
    <div class="note">⚠️ <strong>해석 주의</strong>: 이 값은 베스트셀러 <em>목록 내 비중</em>일 뿐 판매량/매출이 아닙니다.
    또한 과거 "문학 40%" 서술은 <strong>소설+에세이+만화/라이트노벨을 한 덩어리로 합산</strong>한 결과였습니다.
    이 리포트는 세 카테고리를 <strong>분리</strong>했으며, '만화/라이트노벨'은 문학 점유율에 포함하지 않습니다(현재 약 {man_now:.0f}%).</div>
  </div>

  <div class="card">
    <h2>2. 기준 시점별 점유율 + '한강' 효과 분리</h2>
    <p>맨 오른쪽 열은 저자가 '한강'인 도서를 제외하고 재계산한 소설/시/희곡 점유율입니다.
    노벨상(2024-10) 직후 소설 점유율 상승분의 상당 부분이 한강 효과이지만, 한강을 빼더라도
    소설 점유율이 평시 수준으로 완전히 되돌아가지는 않는다는 점이 관찰됩니다.</p>
    <table>
      <tr><th>시점</th><th>소설/시/희곡</th><th>에세이</th><th>만화/라노벨</th><th>경제/자기계발</th><th>소설(한강제외)</th></tr>
      {rows_html}
    </table>
  </div>
</div></body></html>"""
    with open("aladin_trend_report.html", "w", encoding="utf-8") as f:
        f.write(html1)

    # --- Report 2: aladin_texthip_report.html (Han Kang isolation focus) ---
    html2 = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>'텍스트힙' 점검 리포트 — 노벨상 효과 분리 (v2)</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
<style>
  body{{font-family:'Noto Sans KR',sans-serif;background:#fdf2f8;color:#1e293b;padding:40px 20px;line-height:1.6;}}
  .container{{max-width:1000px;margin:0 auto;}}
  header{{text-align:center;margin-bottom:40px;}}
  h1{{font-size:2.2rem;color:#db2777;font-weight:900;margin-bottom:8px;}}
  .subtitle{{color:#64748b;}}
  .card{{background:#fff;border-radius:16px;padding:30px;margin-bottom:32px;box-shadow:0 10px 15px -3px rgba(0,0,0,.05);border:1px solid #fce7f3;}}
  .card h2{{font-size:1.4rem;border-bottom:2px solid #db2777;padding-bottom:8px;margin-bottom:16px;display:inline-block;}}
  .chart-img{{width:100%;border-radius:8px;border:1px solid #fce7f3;margin-top:14px;}}
  .note{{background:#fff7ed;border-left:4px solid #f59e0b;padding:12px 16px;border-radius:0 8px 8px 0;font-size:.92rem;color:#7c2d12;margin-top:14px;}}
  ul{{margin:10px 0 0 18px;}} li{{margin-bottom:6px;}}
</style></head><body>
<div class="container">
  <header>
    <h1>'텍스트힙' 점검 리포트</h1>
    <p class="subtitle">노벨상(한강) 효과를 분리했을 때 문학 베스트셀러 점유율은 어떻게 움직이는가</p>
  </header>

  <div class="note" style="margin-bottom:28px;">⚠️ <strong>보조 참고 자료</strong>: 알라딘 베스트셀러(L2)는 상위권 한정 표본이라 메인 보고서의 <strong>핵심 결론 근거에서는 제외</strong>되었습니다. 추세 참고용입니다. 핵심 근거는 KOSIS(L1)·네이버 검색(L3).</div>

  <div class="card">
    <h2>분석 기준</h2>
    <ul>
      <li>데이터: 알라딘 주간 베스트셀러 Top 100, 36개월(2023.06~2026.05) 캐시.</li>
      <li>'순수 텍스트힙 문학' = <strong>소설/시/희곡 단독</strong>. 에세이·만화/라이트노벨은 별도 카테고리로 분리(합산하지 않음).</li>
      <li>노벨상 효과 분리: 저자에 '한강'이 포함된 도서를 제외하고 점유율을 재계산.</li>
      <li>측정값은 목록 내 <strong>비중</strong>이며 판매량이 아님.</li>
    </ul>
  </div>

  <div class="card">
    <h2>소설/시/희곡 점유율 — 전체 vs '한강' 제외</h2>
    <img class="chart-img" src="data/reports/texthip_filtered_trend.png" alt="한강 제외 소설 점유율 추이">
    <p style="margin-top:14px;">소설/시/희곡 단독 점유율은 2023년 하반기 약 {lit_base:.0f}%에서 2025년 이후 약 {lit_now:.0f}% 수준으로 상승했습니다.
    2024-10 노벨상 직후의 급등분은 '한강' 도서를 제외하면 상당 부분 줄어들지만(회색 점선),
    그 이후로도 평시 수준을 다소 웃도는 흐름이 이어집니다. 이는 노벨상 단발성 효과만으로는 설명되지 않는
    문학 선호의 완만한 상승과 <strong>일관됩니다</strong>.</p>
    <div class="note">⚠️ 단정적 결론(완전 입증)이 아니라 관찰적 경향입니다. 표본은 알라딘 베스트셀러에 한정되며,
    카테고리 분류는 알라딘 2차 분류 기준입니다. 에세이(현재 약 {ess_now:.0f}%)를 포함하면 '넓은 의미의 문학'
    점유율은 더 커지지만, 본 리포트는 보수적으로 소설 단독 지표를 핵심으로 제시합니다.</div>
  </div>
</div></body></html>"""
    with open("aladin_texthip_report.html", "w", encoding="utf-8") as f:
        f.write(html2)
    print("\nRegenerated: aladin_trend_report.html, aladin_texthip_report.html")


if __name__ == "__main__":
    main()
