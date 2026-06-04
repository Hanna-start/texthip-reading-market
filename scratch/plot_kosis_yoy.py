"""KOSIS book-publishing production index — YoY view (seasonality-controlled).

Reads cached L1 data (no API). The raw monthly index has a strong December
seasonal spike every year, so an absolute reading is misleading. Year-over-year
(% change vs same month prior year) removes that seasonality and isolates the
genuine 2024-11~12 contraction.
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT_PATH = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT_PATH):
    plt.rc("font", family=fm.FontProperties(fname=FONT_PATH).get_name())
plt.rc("axes", unicode_minus=False)

REPORTS_DIR = os.path.join("data", "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

s = (
    pd.read_csv("data/l1_market_skeleton.csv")
    .assign(date=lambda d: pd.to_datetime(d["date"]))
    .sort_values("date")
    .set_index("date")["value"]
)
yoy = (s.pct_change(12) * 100).dropna()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 9), sharex=True,
                               gridspec_kw={"height_ratios": [1, 1]})

# Top: raw index (shows the misleading December seasonal spikes)
ax1.plot(s.index, s.values, color="#3b82f6", lw=2, marker="o", ms=3)
ax1.axvline(pd.Timestamp("2024-12-01"), color="orange", ls=":", lw=2, alpha=0.8)
ax1.set_title("서적출판업 생산지수 — 원지수(Raw)\n매년 12월 계절적 급등이 있어 원지수만으로는 비교가 왜곡됨",
              fontsize=12, fontweight="bold")
ax1.set_ylabel("생산지수 (2020=100)")
ax1.grid(True, alpha=0.3)

# Bottom: YoY % — seasonality removed
colors = ["#d0021b" if v < 0 else "#10b981" for v in yoy.values]
ax2.bar(yoy.index, yoy.values, width=20, color=colors, alpha=0.85)
ax2.axhline(0, color="#334155", lw=1)
ax2.axvline(pd.Timestamp("2024-12-01"), color="orange", ls=":", lw=2, alpha=0.8)
dec24 = yoy.get(pd.Timestamp("2024-12-01"))
ax2.annotate(f"2024-12: {dec24:.1f}% YoY\n(시계열 내 최대 낙폭)",
             xy=(pd.Timestamp("2024-12-01"), dec24),
             xytext=(-130, -30), textcoords="offset points",
             fontweight="bold", color="#d0021b", fontsize=10,
             arrowprops=dict(arrowstyle="->", color="#d0021b", lw=1.5))
ax2.set_title("서적출판업 생산지수 — 전년동월 대비(YoY %) · 계절성 제거",
              fontsize=12, fontweight="bold")
ax2.set_ylabel("YoY 변화율 (%)")
ax2.set_xlabel("연도-월")
ax2.grid(True, alpha=0.3)

fig.tight_layout()
out = os.path.join(REPORTS_DIR, "l1_book_yoy.png")
fig.savefig(out, dpi=200)
plt.close(fig)
print("Saved:", out)
print("Deepest YoY troughs:")
print(yoy.sort_values().head(5).round(1).to_string())
