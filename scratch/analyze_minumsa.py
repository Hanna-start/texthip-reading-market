"""Deep-dive: 민음사 — does its revenue growth align with the '민음사 북클럽' /
'텍스트힙' phenomenon among young readers?

(1) 민음사 5-year financials (revenue/operating profit/inventory) from 감사보고서.
(2) Naver DataLab search interest: '민음사 북클럽', '민음사', '텍스트힙', '문학동네', '창비'
    (one request -> directly comparable on the same 0~100 scale).
(3) Combined chart.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io, re, json, zipfile, urllib.request
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

FONT = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(FONT):
    plt.rc("font", family=fm.FontProperties(fname=FONT).get_name())
plt.rc("axes", unicode_minus=False)

DART_KEY = get_secret("DART_API_KEY")
NID, NSEC = get_secret("NAVER_CLIENT_ID"), get_secret("NAVER_CLIENT_SECRET")
B = "https://opendart.fss.or.kr/api"
MINUMSA = "00445124"


def http_get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "M"}), timeout=60).read()


def num(s):
    s = re.sub(r"<[^>]+>", "", s).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "").replace("△", "-")
    if not re.fullmatch(r"-?\d+", s):
        return None
    v = int(s)
    return -v if neg else v


def extract(xml, pat, exclude=()):
    for tr in re.findall(r"<TR[^>]*>.*?</TR>", xml, re.S):
        cells = re.findall(r"<T[ED][^>]*>(.*?)</T[ED]>", tr, re.S)
        if not cells:
            continue
        label = re.sub(r"<[^>]+>", "", cells[0]).strip()
        if not re.search(pat, label) or any(x in label for x in exclude):
            continue
        nums = [n for n in (num(c) for c in cells[1:]) if n is not None and abs(n) >= 1_000_000]
        if nums:
            return nums[0]
    return None


def dart_financials():
    lst = json.loads(http_get(f"{B}/list.json?crtfc_key={DART_KEY}&corp_code={MINUMSA}"
                              f"&bgn_de=20210101&end_de=20261231&pblntf_ty=F&page_count=100").decode())
    rmap = {}
    for it in lst.get("list", []):
        m = re.search(r"감사보고서\s*\((\d{4})\.12\)", it.get("report_nm", ""))
        if m and "연결" not in it.get("report_nm", ""):
            rmap.setdefault(int(m.group(1)), it["rcept_no"])
    rows = []
    for y in sorted(rmap):
        zf = zipfile.ZipFile(io.BytesIO(http_get(f"{B}/document.xml?crtfc_key={DART_KEY}&rcept_no={rmap[y]}")))
        xml = zf.read(zf.namelist()[0]).decode("utf-8", "replace")
        rows.append({
            "year": y,
            "revenue": extract(xml, r"매출액", ("원가", "총이익", "채권")),
            "op_profit": extract(xml, r"영업이익", ("률",)),
            "inventory": extract(xml, r"재고자산", ("평가", "충당", "손상", "비용")),
        })
    return pd.DataFrame(rows)


def naver_trends():
    body = {
        "startDate": "2021-01-01",
        "endDate": "2026-05-31",
        "timeUnit": "month",
        "keywordGroups": [
            {"groupName": "민음사 북클럽", "keywords": ["민음사 북클럽", "민음사북클럽"]},
            {"groupName": "민음사", "keywords": ["민음사"]},
            {"groupName": "텍스트힙", "keywords": ["텍스트힙"]},
            {"groupName": "문학동네", "keywords": ["문학동네"]},
            {"groupName": "창비", "keywords": ["창비"]},
        ],
    }
    req = urllib.request.Request("https://openapi.naver.com/v1/datalab/search",
                                 data=json.dumps(body).encode("utf-8"))
    req.add_header("X-Naver-Client-Id", NID)
    req.add_header("X-Naver-Client-Secret", NSEC)
    req.add_header("Content-Type", "application/json")
    res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
    out = {}
    for g in res["results"]:
        s = pd.Series({pd.Timestamp(d["period"]): d["ratio"] for d in g["data"]})
        out[g["title"]] = s
    return pd.DataFrame(out)


def main():
    fin = dart_financials()
    print("=== 민음사 재무 (억원) ===")
    show = fin.copy()
    for c in ["revenue", "op_profit", "inventory"]:
        show[c] = (show[c] / 1e8).round(1)
    print(show.to_string(index=False))
    fin.to_csv("data/minumsa_financials.csv", index=False, encoding="utf-8-sig")

    trends = naver_trends()
    trends.to_csv("data/minumsa_naver_trends.csv", encoding="utf-8-sig")
    print("\n=== 네이버 검색 관심도 (월, 0~100 공통 스케일) — 연도별 평균 ===")
    print(trends.resample("YE").mean().round(1).to_string())

    # --- chart ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5))

    yrs = fin["year"].tolist()
    rev = (fin["revenue"] / 1e8).tolist()
    op = (fin["op_profit"] / 1e8).tolist()
    ax1.bar(yrs, rev, color="#db2777", alpha=0.85, label="매출액")
    for x, v in zip(yrs, rev):
        ax1.text(x, v + 2, f"{v:.0f}", ha="center", fontsize=9, fontweight="bold", color="#9d174d")
    ax1b = ax1.twinx()
    ax1b.plot(yrs, op, color="#1e293b", lw=2.5, marker="o", label="영업이익")
    for x, v in zip(yrs, op):
        ax1b.annotate(f"{v:.0f}", (x, v), fontsize=8, xytext=(0, 6), textcoords="offset points", ha="center")
    ax1.set_title("민음사 매출액·영업이익 추이 (2021~2025, 억원)\n매출 2023→2025 +44%", fontsize=12, fontweight="bold")
    ax1.set_ylabel("매출액 (억원)", color="#db2777")
    ax1b.set_ylabel("영업이익 (억원)")
    ax1.set_xticks(yrs)
    ax1.legend(loc="upper left", fontsize=9)
    ax1b.legend(loc="upper right", fontsize=9)
    ax1.grid(True, axis="y", alpha=0.3)

    COL = {"민음사 북클럽": "#db2777", "민음사": "#f9a8d4", "텍스트힙": "#f59e0b",
           "문학동네": "#8b5cf6", "창비": "#10b981"}
    for c in trends.columns:
        ax2.plot(trends.index, trends[c], color=COL.get(c, "#888"),
                 lw=2.6 if c in ("민음사 북클럽", "텍스트힙") else 1.6,
                 alpha=0.95 if c in ("민음사 북클럽", "텍스트힙") else 0.6, label=c)
    ax2.set_title("네이버 검색 관심도 (월, 동일 스케일)\n'민음사 북클럽'과 '텍스트힙'의 동행 여부", fontsize=12, fontweight="bold")
    ax2.set_ylabel("검색 관심도 (0~100)")
    ax2.legend(fontsize=9)
    ax2.grid(True, alpha=0.3)

    fig.suptitle("민음사 딥다이브 — 매출 성장과 '북클럽/텍스트힙' 검색 트렌드", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout()
    out = "data/reports/minumsa_deepdive.png"
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("\nSaved:", out)


if __name__ == "__main__":
    main()
