"""Ranked bar chart of publishers by revenue (DART), colored by segment,
plus a focused panel on 문학/일반 trade publishers' 2023->2025 trend."""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT):
    plt.rc("font", family=fm.FontProperties(fname=FONT).get_name())
plt.rc("axes", unicode_minus=False)

df = pd.read_csv("data/dart_all_publishers.csv", encoding="utf-8-sig")
df["rev_latest"] = df["rev_2024"].fillna(df["rev_2025"]).fillna(df["rev_2023"])
df = df.dropna(subset=["rev_latest"]).copy()
df["rev_eok"] = df["rev_latest"] / 1e8

SEG_COLOR = {"문학/일반": "#db2777", "교육": "#3b82f6", "만화/웹툰": "#f59e0b",
             "아동": "#10b981", "실용/IT": "#8b5cf6", "도서소매": "#64748b", "종교": "#94a3b8"}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(17, 10), gridspec_kw={"width_ratios": [1.25, 1]})

# Panel 1: ranked bars (2024 revenue)
d = df.sort_values("rev_eok")
ax1.barh(d["company"], d["rev_eok"], color=[SEG_COLOR.get(s, "#999") for s in d["segment"]])
for y, (v, c) in enumerate(zip(d["rev_eok"], d["company"])):
    ax1.text(v + max(d["rev_eok"]) * 0.005, y, f"{v:,.0f}", va="center", fontsize=7.5)
ax1.set_title("상장·비상장 대표 출판사 매출액 순위 (2024, 억원)\nDART 정기보고서/감사보고서 기반",
              fontsize=12, fontweight="bold")
ax1.set_xlabel("매출액 (억원)")
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in SEG_COLOR.values()]
ax1.legend(handles, SEG_COLOR.keys(), fontsize=8, loc="lower right", title="세그먼트")
ax1.tick_params(axis="y", labelsize=8)
ax1.grid(True, axis="x", alpha=0.3)

# Panel 2: 문학/일반 trade publishers 2023->2025 indexed
trade = df[df["segment"] == "문학/일반"].dropna(subset=["rev_2023", "rev_2025"])
trade = trade.sort_values("rev_2024", ascending=False)
YEARS = [2023, 2024, 2025]
cmap = plt.cm.tab10
for i, (_, r) in enumerate(trade.iterrows()):
    vals = [r["rev_2023"] / 1e8, r["rev_2024"] / 1e8, r["rev_2025"] / 1e8]
    ax2.plot(YEARS, vals, marker="o", lw=2, color=cmap(i % 10), label=r["company"])
    ax2.annotate(r["company"], (2025, vals[-1]), fontsize=7.5, xytext=(4, 0),
                 textcoords="offset points", color=cmap(i % 10))
ax2.axvspan(2023.9, 2024.1, color="orange", alpha=0.1)
ax2.annotate("2024-10 한강 노벨상", (2024, ax2.get_ylim()[1]), fontsize=8, color="darkorange", ha="center", va="top")
ax2.set_title("문학/일반 단행본 출판사 매출 추이 (억원)\n민음사·시공사·인플루엔셜 성장 / 다산·북이십일 둔화",
              fontsize=12, fontweight="bold")
ax2.set_xticks(YEARS)
ax2.set_ylabel("매출액 (억원)")
ax2.grid(True, alpha=0.3)

fig.suptitle("DART 기준 한국 출판사 매출 지형 — 상위는 교육·도서소매, '문학 단행본'은 중간 규모대",
             fontsize=14, fontweight="bold", y=1.01)
fig.tight_layout()
out = "data/reports/dart_all_publishers.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Saved:", out)
print(f"총 {len(df)}개사 · 문학/일반 {len(df[df.segment=='문학/일반'])}개사")
