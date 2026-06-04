"""Centerpiece chart: decompose the literary-segment 'boom' into
(a) Han Kang/Nobel one-off premium vs (b) the ex-Han-Kang base (real terms)."""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT):
    plt.rc("font", family=fm.FontProperties(fname=FONT).get_name())
plt.rc("axes", unicode_minus=False)

df = pd.read_csv("data/dart_all_publishers.csv", encoding="utf-8-sig")
t = df[df.segment == "문학/일반"].copy()
for y in (2023, 2024, 2025):
    t[f"r{y}"] = t[f"rev_{y}"] / 1e8
HK = ["창비", "문학동네"]
hk = t[t.company.isin(HK)]
nh = t[~t.company.isin(HK)]
YEARS = [2023, 2024, 2025]
hk_t = [hk[f"r{y}"].sum() for y in YEARS]
nh_t = [nh[f"r{y}"].sum() for y in YEARS]
DEFL = 1.023 * 1.021
nh_real = [nh_t[0], nh_t[1] / 1.023, nh_t[2] / DEFL]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.3))

# Panel A: stacked bars — base (ex-Han-Kang) + Han Kang publishers
x = range(len(YEARS))
ax1.bar(x, nh_t, color="#475569", label="한강 없는 9개사 (기저)")
ax1.bar(x, hk_t, bottom=nh_t, color="#dc2626", label="한강 보유 2개사 (창비·문학동네)")
for i in x:
    ax1.text(i, nh_t[i] / 2, f"{nh_t[i]:,.0f}", ha="center", color="white", fontsize=10, fontweight="bold")
    ax1.text(i, nh_t[i] + hk_t[i] / 2, f"{hk_t[i]:,.0f}", ha="center", color="white", fontsize=10, fontweight="bold")
    ax1.text(i, nh_t[i] + hk_t[i] + 40, f"합계 {nh_t[i]+hk_t[i]:,.0f}", ha="center", fontsize=9)
# annotate Han Kang premium
ax1.annotate("", xy=(1, nh_t[1] + hk_t[1]), xytext=(1, 584 + 0),
             arrowprops=dict(arrowstyle="<->", color="#dc2626", lw=1.5))
ax1.text(1.32, 760, "한강 프리미엄\n≈ +306억 (2024)\n→ 2025 −18% 반락", color="#dc2626", fontsize=9, fontweight="bold")
ax1.set_xticks(list(x)); ax1.set_xticklabels(YEARS)
ax1.set_ylabel("매출 합계 (억원)")
ax1.set_title("문학 단행본 세그먼트 매출 분해\n2024년 반등은 거의 전부 한강 노벨상 효과", fontsize=12, fontweight="bold")
ax1.legend(fontsize=9, loc="upper left")
ax1.grid(True, axis="y", alpha=0.3)

# Panel B: ex-Han-Kang base — nominal vs real
ax2.plot(YEARS, nh_t, color="#475569", lw=2.6, marker="o", label="명목 매출")
ax2.plot(YEARS, nh_real, color="#dc2626", lw=2.6, ls="--", marker="s", label="실질 매출 (2023 불변가)")
for i, y in enumerate(YEARS):
    ax2.annotate(f"{nh_t[i]:,.0f}", (y, nh_t[i]), fontsize=8, xytext=(0, 7), textcoords="offset points", ha="center", color="#475569")
    ax2.annotate(f"{nh_real[i]:,.0f}", (y, nh_real[i]), fontsize=8, xytext=(0, -14), textcoords="offset points", ha="center", color="#dc2626")
ax2.text(2024, nh_real[0] - 70, f"명목 +{(nh_t[2]/nh_t[0]-1)*100:.1f}%  →  실질 {(nh_real[2]/nh_real[0]-1)*100:.1f}%",
         ha="center", fontsize=10, fontweight="bold", color="#0f172a",
         bbox=dict(facecolor="#fef9c3", edgecolor="#eab308"))
ax2.set_xticks(YEARS)
ax2.set_ylabel("매출 합계 (억원)")
ax2.set_title("한강 효과를 뺀 '기저' 문학시장\n명목 횡보, 실질로는 역성장(−1.9%)", fontsize=12, fontweight="bold")
ax2.legend(fontsize=9)
ax2.grid(True, alpha=0.3)

fig.suptitle("핵심 분해: '문학 붐'은 한강 일회성 효과 + 실질 역성장하는 기저", fontsize=14, fontweight="bold", y=1.02)
fig.tight_layout()
out = "data/reports/segment_decomposition.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Saved:", out)
print("한강보유:", [round(v) for v in hk_t], "| 한강없음 명목:", [round(v) for v in nh_t], "| 실질:", [round(v) for v in nh_real])
