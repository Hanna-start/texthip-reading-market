"""Visualize listed publishers' revenue & inventory (DART) — the corporate ground truth.

Story the data tells: traditional book publishers (general/children/education) are
flat-to-declining in revenue and destocking inventory 2023->2025, while the only growth
is in webtoon/webnovel digital IP. No sign of a 'reading-market revival'.
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT_PATH = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT_PATH):
    plt.rc("font", family=fm.FontProperties(fname=FONT_PATH).get_name())
plt.rc("axes", unicode_minus=False)

df = pd.read_csv("data/dart_publisher_financials.csv", encoding="utf-8-sig")
rev = df[df["metric"] == "revenue"].pivot(index="company", columns="year", values="value_krw")
inv = df[df["metric"] == "inventory"].pivot(index="company", columns="year", values="value_krw")

TRAD = ["웅진씽크빅", "삼성출판사", "예림당", "NE능률", "비상교육"]   # traditional book/education
DIGI = ["디앤씨미디어", "키다리스튜디오", "미스터블루", "대원미디어"]      # webtoon/webnovel/IP
RETAIL = ["예스24"]
YEARS = [2023, 2024, 2025]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

# --- Panel 1: revenue indexed to 2023 = 100 ---
def idx(row):
    return [row[y] / row[2023] * 100 for y in YEARS]

for c in TRAD:
    ax1.plot(YEARS, idx(rev.loc[c]), color="#64748b", lw=2, marker="o", alpha=0.9)
    ax1.annotate(c, (2025, idx(rev.loc[c])[-1]), fontsize=8, color="#475569", xytext=(4, 0), textcoords="offset points")
for c in DIGI:
    ax1.plot(YEARS, idx(rev.loc[c]), color="#db2777", lw=2.5, marker="s")
    ax1.annotate(c, (2025, idx(rev.loc[c])[-1]), fontsize=8, color="#db2777", xytext=(4, 0), textcoords="offset points")
for c in RETAIL:
    ax1.plot(YEARS, idx(rev.loc[c]), color="#0ea5e9", lw=2, ls="--", marker="^")
    ax1.annotate(c, (2025, idx(rev.loc[c])[-1]), fontsize=8, color="#0369a1", xytext=(4, 0), textcoords="offset points")

ax1.axhline(100, color="#334155", ls=":", lw=1)
ax1.plot([], [], color="#64748b", lw=2, marker="o", label="전통 출판(종합/아동/교육)")
ax1.plot([], [], color="#db2777", lw=2.5, marker="s", label="웹툰/웹소설/IP")
ax1.plot([], [], color="#0ea5e9", lw=2, ls="--", marker="^", label="도서소매(참고)")
ax1.set_title("상장 출판사 매출액 추이 (2023=100)\n전통 출판은 횡보·감소, 성장은 웹툰/웹소설에 집중",
              fontsize=12, fontweight="bold")
ax1.set_xticks(YEARS)
ax1.set_ylabel("매출 지수 (2023=100)")
ax1.legend(fontsize=9, loc="upper left")
ax1.grid(True, alpha=0.3)

# --- Panel 2: traditional publishers' inventory indexed to 2023 = 100 (destocking) ---
for c in TRAD:
    if c in inv.index and inv.loc[c].get(2023):
        ax2.plot(YEARS, [inv.loc[c][y] / inv.loc[c][2023] * 100 for y in YEARS],
                 color="#2563eb", lw=2, marker="o", alpha=0.85)
        ax2.annotate(c, (2025, inv.loc[c][2025] / inv.loc[c][2023] * 100),
                     fontsize=8, color="#1e40af", xytext=(4, 0), textcoords="offset points")
ax2.axhline(100, color="#334155", ls=":", lw=1)
ax2.set_title("전통 출판사 재고자산 추이 (2023=100)\n대체로 재고 축소 — 수요 위축과 일관",
              fontsize=12, fontweight="bold")
ax2.set_xticks(YEARS)
ax2.set_ylabel("재고자산 지수 (2023=100)")
ax2.grid(True, alpha=0.3)

fig.suptitle("DART 재무제표(L0): '독서시장 회복'은 출판사 실적에서 확인되지 않는다",
             fontsize=14, fontweight="bold", y=1.01)
fig.tight_layout()
out = os.path.join("data", "reports", "dart_publisher_financials.png")
fig.savefig(out, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Saved:", out)

# Print growth summary
print("\n=== 매출 2023->2025 변화율 ===")
for c in rev.index:
    g = (rev.loc[c][2025] / rev.loc[c][2023] - 1) * 100
    print(f"  {c:10s} {g:+6.1f}%")
ga = rev.loc[TRAD][YEARS].sum()
gb = rev.loc[DIGI][YEARS].sum()
print(f"\n전통출판 합계 매출(억): {(ga/1e8).round(0).to_dict()}  -> {(ga[2025]/ga[2023]-1)*100:+.1f}%")
print(f"웹툰/웹소설 합계 매출(억): {(gb/1e8).round(0).to_dict()}  -> {(gb[2025]/gb[2023]-1)*100:+.1f}%")
