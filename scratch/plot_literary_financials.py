"""Visualize literary/trade publishers' revenue & inventory (DART audit reports)."""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT):
    plt.rc("font", family=fm.FontProperties(fname=FONT).get_name())
plt.rc("axes", unicode_minus=False)

df = pd.read_csv("data/dart_literary_financials.csv", encoding="utf-8-sig")
rev = df[df.metric == "revenue"].pivot(index="company", columns="year", values="value_krw") / 1e8
inv = df[df.metric == "inventory"].pivot(index="company", columns="year", values="value_krw") / 1e8
YEARS = [2023, 2024, 2025]
COLORS = {"김영사": "#0ea5e9", "민음사": "#db2777", "문학동네": "#8b5cf6"}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.5))

for c in rev.index:
    ax1.plot(YEARS, [rev.loc[c][y] for y in YEARS], color=COLORS.get(c, "#333"),
             lw=2.6, marker="o", ms=7, label=c)
    for y in YEARS:
        ax1.annotate(f"{rev.loc[c][y]:.0f}", (y, rev.loc[c][y]), fontsize=8,
                     ha="center", va="bottom", color=COLORS.get(c, "#333"))
ax1.axvspan(2023.9, 2024.1, color="orange", alpha=0.12)
ax1.annotate("2024-10 한강 노벨상", (2024, ax1.get_ylim()[1]), fontsize=8, color="darkorange", ha="center", va="top")
ax1.set_title("문학 출판사 매출액 추이 (DART 감사보고서)\n민음사 +45%, 문학동네 +14%(24년 급등 후 하락), 김영사 −3%",
              fontsize=12, fontweight="bold")
ax1.set_xticks(YEARS); ax1.set_ylabel("매출액 (억원)"); ax1.legend(fontsize=10); ax1.grid(True, alpha=0.3)

for c in inv.index:
    ax2.plot(YEARS, [inv.loc[c][y] for y in YEARS], color=COLORS.get(c, "#333"),
             lw=2.6, marker="s", ms=7, label=c)
    for y in YEARS:
        ax2.annotate(f"{inv.loc[c][y]:.0f}", (y, inv.loc[c][y]), fontsize=8,
                     ha="center", va="bottom", color=COLORS.get(c, "#333"))
ax2.set_title("문학 출판사 재고자산 추이\n세 곳 모두 재고 증가 (교육 출판사의 재고 축소와 대조)",
              fontsize=12, fontweight="bold")
ax2.set_xticks(YEARS); ax2.set_ylabel("재고자산 (억원)"); ax2.legend(fontsize=10); ax2.grid(True, alpha=0.3)

fig.suptitle("비상장 문학 출판사 재무 — 교육·웹툰과 다른, 실제 '문학 단행본' 시장 신호",
             fontsize=14, fontweight="bold", y=1.02)
fig.tight_layout()
out = "data/reports/dart_literary_financials.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Saved:", out)
for c in rev.index:
    print(f"  {c}: 매출 {(rev.loc[c][2025]/rev.loc[c][2023]-1)*100:+.1f}% | 재고 {(inv.loc[c][2025]/inv.loc[c][2023]-1)*100:+.1f}%")
