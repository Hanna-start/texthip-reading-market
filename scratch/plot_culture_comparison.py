import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# Font setup
font_path = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(font_path):
    plt.rc("font", family=fm.FontProperties(fname=font_path).get_name())
plt.rc("axes", unicode_minus=False)

apiKey = get_secret("KOSIS_API_KEY")
url = (
    "https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList"
    f"&apiKey={apiKey}&itmId=T1+&objL1=T+J5811+J5914+R90+"
    "&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8="
    "&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"
)

NAMES = {"T": "전체 서비스업", "J5811": "서적출판업", "J5914": "영화관 운영업", "R90": "창작·예술 서비스업"}
COLORS = {"T": "#10b981", "J5811": "#3b82f6", "J5914": "#d0021b", "R90": "#8b5cf6"}

try:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as response:
        data = response.read().decode("utf-8")
    if data.strip().endswith(";"):
        data = data.strip()[:-1]
    data = re.sub(r"(\{|,)\s*([a-zA-Z0-9_]+)\s*:", r'\1"\2":', data)
    parsed = json.loads(data)

    rec = []
    for row in parsed:
        c1, dt, val = row.get("C1"), row.get("PRD_DE", ""), row.get("DT", "0")
        if len(dt) == 6:
            try:
                rec.append({"date": pd.Timestamp(f"{dt[:4]}-{dt[4:]}-01"), "code": c1, "value": float(val)})
            except ValueError:
                continue
    df = pd.DataFrame(rec).pivot(index="date", columns="code", values="value").sort_index()
    yoy = (df.pct_change(12) * 100).dropna()

    # ---- Two-panel: raw index (top) + YoY (bottom) ----
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

    for code in ["T", "J5811", "J5914", "R90"]:
        ax1.plot(df.index, df[code], color=COLORS[code], lw=2,
                 ls="--" if code == "T" else "-", label=NAMES[code])
    dec = pd.Timestamp("2024-12-01")
    ax1.axvline(dec, color="orange", ls=":", lw=2, alpha=0.8)
    ax1.set_title("부문별 생산지수 — 원지수(Raw)\n매년 12월 계절 급등이 섞여 있어 비교에 부적합 (아래 YoY로 판단)",
                  fontsize=12, fontweight="bold")
    ax1.set_ylabel("생산지수 (2020=100)")
    ax1.legend(loc="upper left", fontsize=10)
    ax1.grid(True, alpha=0.3)

    for code in ["T", "J5811", "J5914", "R90"]:
        ax2.plot(yoy.index, yoy[code], color=COLORS[code], lw=2,
                 ls="--" if code == "T" else "-", marker="o", ms=3, label=NAMES[code])
    ax2.axhline(0, color="#334155", lw=1)
    ax2.axvline(dec, color="orange", ls=":", lw=2, alpha=0.8)
    # Annotate Dec 2024 divergence
    for code, off in [("J5811", (8, -6)), ("J5914", (8, 6)), ("R90", (8, 10))]:
        v = yoy.loc[dec, code]
        ax2.annotate(f"{NAMES[code]} {v:+.1f}%", xy=(dec, v), xytext=(40, off[1]*3),
                     textcoords="offset points", fontsize=9, fontweight="bold",
                     color=COLORS[code], arrowprops=dict(arrowstyle="->", color=COLORS[code], lw=1))
    ax2.set_title("부문별 생산지수 — 전년동월비(YoY %) · 계절성 제거\n"
                  "2024-12: 출판(-24.9%)·영화관(-24.3%)은 동반 급락했으나 창작·예술(-1.4%)은 거의 평탄",
                  fontsize=12, fontweight="bold")
    ax2.set_ylabel("YoY 변화율 (%)")
    ax2.set_xlabel("연도-월")
    ax2.legend(loc="lower left", fontsize=10)
    ax2.grid(True, alpha=0.3)

    fig.tight_layout()
    out_path = os.path.join("data", "reports", "l4_culture_vs_total.png")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out_path)
    print("\n=== 2024-12 YoY ===")
    print(yoy.loc[dec].rename(NAMES).round(1).to_string())

except Exception as e:
    print("Error:", e)
