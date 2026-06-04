"""Compare official 문체부 bookstore-retail establishment count (KOSIS DT_113_STBL_1024752)
with the private 동네서점 registry — to show stock(↑ in both) vs flow(↓ only in private).
Output: data/reports/bookstore_official_vs_donne.png
"""
import os, sys
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

fp = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(fp):
    plt.rc("font", family=fm.FontProperties(fname=fp).get_name())
plt.rc("axes", unicode_minus=False)
OUT = "data/reports"; os.makedirs(OUT, exist_ok=True)
INK = "#0f172a"; RED = "#dc2626"; GOOD = "#16a34a"; SLATE = "#64748b"; AMBER = "#d97706"; NAVY = "#1e3a8a"; GREY = "#cbd5e1"

off = pd.read_csv("data/bookstore_official_kosis.csv")
col = "서적잡지_소매업(서점)_사업체수"
don = pd.read_csv("data/donne_bookstore_yearly.csv")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.6))

# ---- Panel 1: official establishment count ----
yrs = off["year"].astype(int).tolist()
vals = off[col].tolist()
bars = ax1.bar(yrs, vals, color=NAVY, width=0.62)
for b in bars[-3:]:
    b.set_color(AMBER)
for x, v in zip(yrs, vals):
    ax1.text(x, v + 120, f"{v:,.0f}", ha="center", fontsize=8, color=INK)
ax1.set_title("공식 통계: 서점(서적·잡지 소매업) 사업체수\n문체부 콘텐츠산업조사 (국가승인통계)", fontsize=12, fontweight="bold")
ax1.set_ylabel("사업체 수 (개)")
ax1.annotate("2021·2023년 급증은\n조사방식·산업분류 변경 영향 의심\n(연도 단순비교 주의)",
             xy=(2023, vals[-1]), xytext=(2015.5, 7300), fontsize=8.5, color=AMBER,
             arrowprops=dict(arrowstyle="->", color=AMBER))
ax1.text(0.5, -0.17, "→ '서점이 사라진다'와 달리, 공식 총수는 줄지 않았다 (오히려 증가)",
         transform=ax1.transAxes, ha="center", fontsize=9.5, color=RED, fontweight="bold")
ax1.set_ylim(0, 9200)

# ---- Panel 2: 동네서점 stock vs flow ----
ax2.bar(don["year"], don["new_openings"], color=GREY, width=0.6, label="연간 신규 개점 (flow)")
for x, v in zip(don["year"], don["new_openings"]):
    if pd.notna(v):
        ax2.text(x, v + 3, f"{v:.0f}", ha="center", fontsize=8, color=SLATE)
ax2b = ax2.twinx()
ax2b.plot(don["year"], don["operating_total"], "-o", color=GOOD, lw=2.2, label="운영 중 총수 (stock)")
ax2b.set_ylabel("운영 중 서점 총수 (개)", color=GOOD)
ax2.set_title("민간 동네서점 데이터: 총수는 ↑, 신규개점은 ↓\n(주식회사 동네서점 / bookshopmap)", fontsize=12, fontweight="bold")
ax2.set_ylabel("연간 신규 개점 (개)")
ax2.set_ylim(0, 160)
l1, lb1 = ax2.get_legend_handles_labels()
l2, lb2 = ax2b.get_legend_handles_labels()
ax2.legend(l1 + l2, lb1 + lb2, fontsize=9, loc="upper right")
ax2.text(0.5, -0.17, "→ 사라지는 게 아니라 '새로 여는 속도'가 둔화 (stock≠flow)",
         transform=ax2.transAxes, ha="center", fontsize=9.5, color=RED, fontweight="bold")

fig.suptitle("독립서점은 정말 사라지고 있나? — 공식 통계 vs 민간 데이터는 '다른 것'을 측정한다",
             fontsize=13.5, fontweight="bold", y=1.02)
fig.tight_layout()
path = os.path.join(OUT, "bookstore_official_vs_donne.png")
fig.savefig(path, dpi=130, bbox_inches="tight")
print("saved", path)
