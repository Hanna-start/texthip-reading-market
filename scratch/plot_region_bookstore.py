"""Region bookstore change 2021->2024 (통계청 전국사업체조사 census, KSIC G47611).
Output: data/reports/region_bookstore_change.png
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

fp = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(fp):
    plt.rc("font", family=fm.FontProperties(fname=fp).get_name())
plt.rc("axes", unicode_minus=False)
OUT = "data/reports"; os.makedirs(OUT, exist_ok=True)
GOOD = "#16a34a"; RED = "#dc2626"; NAVY = "#1e3a8a"; SLATE = "#64748b"

df = pd.read_csv("data/region_bookstore_kosis.csv")
nat = df[df["region"] == "전국"].iloc[0]
reg = df[df["region"] != "전국"].copy().sort_values("change_2021_2024_pct")

fig, ax = plt.subplots(figsize=(9.5, 7))
colors = [GOOD if v > 0.5 else (SLATE if abs(v) <= 0.5 else RED) for v in reg["change_2021_2024_pct"]]
bars = ax.barh(reg["region"], reg["change_2021_2024_pct"], color=colors)
for b, v, n21, n24 in zip(bars, reg["change_2021_2024_pct"], reg["n_2021"], reg["n_2024"]):
    x = b.get_width()
    ax.text(x + (0.3 if x >= 0 else -0.3), b.get_y() + b.get_height()/2,
            f"{v:+.1f}%  ({n21:.0f}→{n24:.0f})", va="center",
            ha="left" if x >= 0 else "right", fontsize=8.5,
            color=GOOD if x > 0.5 else (SLATE if abs(x) <= 0.5 else RED))
ax.axvline(0, color="#0f172a", lw=1)
ax.axvline(nat["change_2021_2024_pct"], color=NAVY, lw=1.4, ls="--")
ax.text(nat["change_2021_2024_pct"], 16.6, f"전국 {nat['change_2021_2024_pct']:+.1f}%",
        color=NAVY, fontsize=9, fontweight="bold", ha="center")
ax.set_xlim(-11, 22)
ax.set_xlabel("서점 사업체수 증감률 (2021 → 2024, %)")
ax.set_title("어느 지역의 서점이 늘었나? — 17개 시도 (통계청 전국사업체조사 센서스)\n"
             "서적·잡지류 소매업(KSIC G47611) · 같은 조사로 전 지역 일관 비교",
             fontsize=12.5, fontweight="bold")
ax.text(0.5, -0.085, "증가한 곳은 소규모 5개 시도(세종·제주·인천·강원·충남)뿐, 절대수도 작다 — "
        "대도시(서울·부산·대구·경남)는 모두 감소, 전국 합계는 오히려 -3.4%",
        transform=ax.transAxes, ha="center", fontsize=9, color=RED, fontweight="bold")
fig.tight_layout()
path = os.path.join(OUT, "region_bookstore_change.png")
fig.savefig(path, dpi=130, bbox_inches="tight")
print("saved", path)
