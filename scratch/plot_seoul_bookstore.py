"""Seoul bookstore establishments 2021~2024 (통계청 전국사업체조사 census).
Output: data/reports/seoul_bookstore.png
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
INK = "#0f172a"; RED = "#dc2626"; GOOD = "#16a34a"; SLATE = "#64748b"; NAVY = "#1e3a8a"; AMBER = "#d97706"

df = pd.read_csv("data/seoul_bookstore_kosis.csv")
df = df[df["year"] >= 2021]
yrs = df["year"].astype(int).tolist()
book = df["서적·잡지류 소매업(서점)"].tolist()
bookst = df["서적·문구용품 소매업"].tolist()

fig, ax = plt.subplots(figsize=(8.5, 5.2))
ax.plot(yrs, book, "-o", color=NAVY, lw=2.4, ms=8, label="서적·잡지류 소매업 (순수 '서점')")
for x, v in zip(yrs, book):
    ax.text(x, v + 18, f"{v:,.0f}", ha="center", fontsize=10, color=NAVY, fontweight="bold")
ax.plot(yrs, bookst, "--s", color=SLATE, lw=1.6, ms=6, label="서적·문구용품 소매업 (문구 포함, 우축)")

ax.annotate("2021→2023 완만한 감소 (-8.8%)", xy=(2022, 1388), xytext=(2021.05, 1250),
            fontsize=9.5, color=RED)
ax.annotate("2024 소폭 반등 (+1.0%)\n— '붐'이라 할 수준 아님", xy=(2024, 1326), xytext=(2022.6, 1180),
            fontsize=9.5, color=AMBER, arrowprops=dict(arrowstyle="->", color=AMBER))

ax.set_title("서울 서점 사업체수 추이 (2021~2024)\n통계청 전국사업체조사 — 행정 등록 기반 센서스(공신력 최상)",
             fontsize=12.5, fontweight="bold")
ax.set_ylabel("사업체 수 (개)")
ax.set_ylim(1100, 3500)
ax.set_xticks(yrs)
ax.legend(fontsize=9.5, loc="center right")
ax.text(0.5, -0.13, "텍스트힙 피크(2024.8)에도 서울 서점은 붐 없이 완만한 감소 후 횡보 — '서점이 사라진다'도 '붐'도 아님",
        transform=ax.transAxes, ha="center", fontsize=9.2, color=RED, fontweight="bold")
fig.tight_layout()
path = os.path.join(OUT, "seoul_bookstore.png")
fig.savefig(path, dpi=130, bbox_inches="tight")
print("saved", path)
