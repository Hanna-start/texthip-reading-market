"""Generate figures for the NEW report (original question: is text-hip in the reading market).
Outputs to data/reports/: texthip_search_reality.png, tumblbug_decomposition.png,
bookstore_openings.png
"""
import os, sys
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np

fp = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(fp):
    plt.rc("font", family=fm.FontProperties(fname=fp).get_name())
plt.rc("axes", unicode_minus=False)
OUT = "data/reports"
os.makedirs(OUT, exist_ok=True)

INK = "#0f172a"; RED = "#dc2626"; GOOD = "#16a34a"; SLATE = "#64748b"; AMBER = "#d97706"
NAVY = "#1e3a8a"; GREY = "#cbd5e1"

# ---------- FIG 1: search reality ----------
sv = pd.read_csv("data/texthip_absolute_volume.csv")
sv = sv[sv["month"] < "2026-06"]  # drop incomplete current month
sa = pd.read_csv("data/naver_searchad_absolute.csv").set_index("keyword")["total"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.5, 1]})
x = pd.to_datetime(sv["month"] + "-01")
ax1.fill_between(x, sv["abs_volume"], color=RED, alpha=0.12)
ax1.plot(x, sv["abs_volume"], color=RED, lw=2.2)
peak = sv.loc[sv["abs_volume"].idxmax()]
ax1.annotate(f"피크 {int(peak['abs_volume']):,}/월\n(2024-08)",
             xy=(pd.to_datetime(peak["month"] + "-01"), peak["abs_volume"]),
             xytext=(pd.to_datetime("2025-03-01"), peak["abs_volume"] * 0.92),
             fontsize=10, color=RED, fontweight="bold",
             arrowprops=dict(arrowstyle="->", color=RED))
last = sv.iloc[-1]
ax1.annotate(f"현재 ~{int(last['abs_volume']):,}/월",
             xy=(x.iloc[-1], last["abs_volume"]),
             xytext=(pd.to_datetime("2025-09-01"), last["abs_volume"] + 1800),
             fontsize=10, color=SLATE,
             arrowprops=dict(arrowstyle="->", color=SLATE))
ax1.set_title("'텍스트힙' 추정 절대 검색량 (월, PC+모바일)", fontsize=13, fontweight="bold")
ax1.set_ylabel("월간 검색 수 (추정)")
ax1.grid(alpha=0.25)

# right: current monthly volume comparison
terms = ["민음사", "세계문학전집", "시집", "독립서점", "독서모임", "텍스트힙", "독립출판", "동네서점"]
vals = [sa.get(t, 0) for t in terms]
colors = [NAVY if t != "텍스트힙" else RED for t in terms]
ypos = np.arange(len(terms))[::-1]
ax2.barh(ypos, vals, color=colors)
for y, v in zip(ypos, vals):
    ax2.text(v + max(vals) * 0.01, y, f"{v:,}", va="center", fontsize=9,
             color=INK, fontweight="bold")
ax2.set_yticks(ypos); ax2.set_yticklabels(terms, fontsize=10)
ax2.set_title("현재 월 검색량 비교 — 텍스트힙은 니치", fontsize=13, fontweight="bold")
ax2.set_xlabel("월간 검색 수")
ax2.set_xlim(0, max(vals) * 1.15)
ax2.grid(axis="x", alpha=0.25)
fig.tight_layout()
fig.savefig(f"{OUT}/texthip_search_reality.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("saved texthip_search_reality.png")

# ---------- FIG 2: tumblbug decomposition ----------
tb = pd.read_csv("data/tumblbug_publication_raw.csv")
tb["year"] = pd.to_datetime(tb["fundingStartDate"], errors="coerce").dt.year
LIT = ["문학", "에세이", "그림책", "아트북"]
years = list(range(2018, 2026))
tmpl = [((tb.year == y) & (tb.categoryName == "전자책 · 템플릿")).sum() for y in years]
lit = [((tb.year == y) & (tb.categoryName.isin(LIT))).sum() for y in years]
other = [((tb.year == y) & (~tb.categoryName.isin(LIT + ["전자책 · 템플릿"]))).sum() for y in years]

fig, ax = plt.subplots(figsize=(12, 5.6))
w = 0.6
ax.bar(years, tmpl, w, label="전자책·템플릿 (디지털 부업상품)", color=AMBER)
ax.bar(years, other, w, bottom=tmpl, label="기타 (잡지·실용·인문 등)", color=GREY)
ax.bar(years, lit, w, bottom=np.array(tmpl) + np.array(other),
       label="문학계열 (문학·에세이·그림책·아트북)", color=NAVY)
ax.plot(years, lit, "o-", color=RED, lw=2.4, ms=6, label="문학계열 (라인)")
for xx, yy, base in zip(years, lit, np.array(tmpl) + np.array(other)):
    ax.text(xx, base + yy + 30, str(yy), ha="center", fontsize=8.5, color=RED, fontweight="bold")
ax.annotate("2023 +81% 폭증\n= 디지털 부업상품,\n문학 아님",
            xy=(2023, tmpl[5] * 0.6), xytext=(2020.4, 1750),
            fontsize=10, color=AMBER, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=AMBER))
ax.set_title("텀블벅 '출판' 크라우드펀딩 분해 — 문학 독립출판은 오히려 감소",
             fontsize=14, fontweight="bold")
ax.set_ylabel("프로젝트 수 (건)")
ax.set_xticks(years)
ax.legend(fontsize=9.5, loc="upper left")
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(f"{OUT}/tumblbug_decomposition.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("saved tumblbug_decomposition.png")

# ---------- FIG 3: bookstore openings ----------
bk = pd.read_csv("data/donne_bookstore_yearly.csv")
bo = bk.dropna(subset=["new_openings"])
fig, ax = plt.subplots(figsize=(12, 5.4))
bars = ax.bar(bo["year"], bo["new_openings"], 0.6, color=RED, alpha=0.85, label="연간 신규 개점")
for _, r in bo.iterrows():
    ax.text(r["year"], r["new_openings"] + 2, int(r["new_openings"]), ha="center",
            fontsize=9, fontweight="bold", color=RED)
ax2 = ax.twinx()
ax2.plot(bk["year"], bk["operating_total"], "o-", color=NAVY, lw=2.2, ms=5,
         label="운영 중 서점 총수(우축)")
ax.annotate("정점 143", xy=(2018, 143), xytext=(2018, 120), fontsize=9, color=RED, ha="center")
ax.annotate("역대 최저 36\n(텍스트힙 이후)", xy=(2025, 36), xytext=(2023.4, 60),
            fontsize=10, color=RED, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=RED))
ax.set_title("독립서점 신규 개점 추이 — 텍스트힙 기간에도 둔화 지속",
             fontsize=14, fontweight="bold")
ax.set_ylabel("연간 신규 개점 (건)", color=RED)
ax2.set_ylabel("운영 중 서점 총수", color=NAVY)
ax.set_xticks(bo["year"])
ax.set_ylim(0, 160)
ax.grid(axis="y", alpha=0.2)
lines = [bars] + ax2.get_lines()
ax.legend(lines, ["연간 신규 개점", "운영 중 서점 총수(우축)"], fontsize=9.5, loc="upper right")
fig.tight_layout()
fig.savefig(f"{OUT}/bookstore_openings.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("saved bookstore_openings.png")
print("ALL DONE")
