"""Reality check: did 'text-hip' actually revive the reading market?

Three honest panels from cached data (no API):
  1. 텍스트힙 search interest — a spike that faded (transient fad).
  2. 일반 독서 search interest — secular DECLINE, not a rise.
  3. 서적출판 생산지수 — flat (~100) for years, no structural growth.

Conclusion the chart supports: the discourse spiked briefly; the actual reading
market shows no sustained recovery.
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

FONT_PATH = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT_PATH):
    plt.rc("font", family=fm.FontProperties(fname=FONT_PATH).get_name())
plt.rc("axes", unicode_minus=False)

l3 = pd.read_csv("data/l3_naver_trends.csv"); l3["date"] = pd.to_datetime(l3["date"])
def ser(m): return l3[l3["metric"] == m].sort_values("date").set_index("date")["value"]
th = ser("naver_search_phenomenon_texthip")
gen = ser("naver_search_general")
l1 = pd.read_csv("data/l1_market_skeleton.csv"); l1["date"] = pd.to_datetime(l1["date"])
l1 = l1.sort_values("date").set_index("date")["value"]

fig, axes = plt.subplots(3, 1, figsize=(13, 11))

# 1. texthip — spike & fade
axes[0].fill_between(th.index, th.values, color="#db2777", alpha=0.3)
axes[0].plot(th.index, th.values, color="#db2777", lw=2)
axes[0].axvspan(pd.Timestamp("2024-08-01"), pd.Timestamp("2025-02-01"), color="orange", alpha=0.12)
axes[0].set_title("① '텍스트힙' 검색 관심도 — 2024년 하반기 반짝 유행 후 소멸 (최근 약 0.1)",
                  fontsize=12, fontweight="bold")
axes[0].set_ylabel("검색 관심도")
axes[0].grid(True, alpha=0.3)

# 2. general reading — secular decline
gy = gen.resample("YE").mean()
axes[1].plot(gen.index, gen.values, color="#94a3b8", lw=1, alpha=0.6, label="월별")
axes[1].plot(gy.index, gy.values, color="#0f172a", lw=2.5, marker="o", label="연평균(추세)")
axes[1].set_title("② 일반 독서('독서/책읽기') 검색 관심도 — 추세적 하락 (텍스트힙 시기에도 반등 없음)",
                  fontsize=12, fontweight="bold")
axes[1].set_ylabel("검색 관심도")
axes[1].legend(fontsize=9)
axes[1].grid(True, alpha=0.3)

# 3. publishing index — flat
axes[2].plot(l1.index, l1.values, color="#3b82f6", lw=1.5, alpha=0.6, label="월별 원지수")
ly = l1.resample("YE").mean()
axes[2].plot(ly.index, ly.values, color="#1e40af", lw=2.5, marker="s", label="연평균")
axes[2].axhline(100, color="#64748b", ls="--", lw=1)
axes[2].set_title("③ 서적출판업 생산지수 — 수년째 100 안팎 횡보 (구조적 성장 없음)",
                  fontsize=12, fontweight="bold")
axes[2].set_ylabel("생산지수 (2020=100)")
axes[2].set_xlabel("연도")
axes[2].legend(fontsize=9)
axes[2].grid(True, alpha=0.3)

fig.suptitle("Reality Check: '텍스트힙'은 독서시장을 되살렸는가? — 데이터상 '지속적 회복' 근거 없음",
             fontsize=14, fontweight="bold", y=1.00)
fig.tight_layout()
out = os.path.join("data", "reports", "reality_check.png")
fig.savefig(out, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Saved:", out)
print("texthip peak:", th.idxmax().date(), round(th.max(), 2), "| recent6m avg:", round(th.tail(26).mean(), 2))
print("general reading yearly:", gy.round(2).to_dict())
print("publishing yearly:", ly.round(1).to_dict())
