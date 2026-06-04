"""All-region 서적·잡지류 소매업(서점, KSIC G47611) 사업체수 — SAME survey (통계청 전국사업체조사).
Compare 2021 (10차 INH_1K52D01_NN) vs 2024 (11차 INH_DT_1K52F01_NN), C1=region(NN), C3=계(0), ITM T1.
This is the consistent-survey way to ask 'which region's bookstores grew'.
Output: data/region_bookstore_kosis.csv
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, csv

apiKey = get_secret("KOSIS_API_KEY")
CODE = "G47611"
# KOSIS table-suffix -> region name, and the C1 행정구역 code used inside each table
REGIONS = {
    "11": ("서울", "11"), "21": ("부산", "21"), "22": ("대구", "22"), "23": ("인천", "23"),
    "24": ("광주", "24"), "25": ("대전", "25"), "26": ("울산", "26"), "29": ("세종", "29"),
    "31": ("경기", "31"), "32": ("강원", "32"), "33": ("충북", "33"), "34": ("충남", "34"),
    "35": ("전북", "35"), "36": ("전남", "36"), "37": ("경북", "37"), "38": ("경남", "38"),
    "39": ("제주", "39"),
}

def call(tbl, c1, s, e):
    p = {"method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
         "orgId": "101", "tblId": tbl, "prdSe": "Y", "itmId": "T1",
         "objL1": c1, "objL2": CODE, "objL3": "0", "startPrdDe": s, "endPrdDe": e}
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(p)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        raw = urllib.request.urlopen(req).read().decode('utf-8')
        if raw.strip().endswith(';'):
            raw = raw.strip()[:-1]
        rows = json.loads(raw)
    except Exception as e2:
        return {}
    out = {}
    if isinstance(rows, list):
        for r in rows:
            try:
                out[r.get("PRD_DE")] = float(r.get("DT"))
            except (TypeError, ValueError):
                pass
    return out

results = []
for nn, (name, c1) in REGIONS.items():
    s10 = call(f"INH_1K52D01_{nn}", c1, "2021", "2023")     # 10차
    s11 = call(f"INH_DT_1K52F01_{nn}", c1, "2023", "2024")  # 11차
    v2021 = s10.get("2021")
    v2024 = s11.get("2024")
    chk23 = (s10.get("2023"), s11.get("2023"))  # continuity
    pct = (v2024 / v2021 - 1) * 100 if (v2021 and v2024) else None
    results.append([name, v2021, v2024, pct, chk23[0], chk23[1]])

results.sort(key=lambda r: (r[3] is None, -(r[3] or 0)))

out = os.path.join(os.path.dirname(__file__), os.pardir, "data", "region_bookstore_kosis.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["region", "n_2021", "n_2024", "change_pct", "n_2023_10th", "n_2023_11th"])
    for row in results:
        w.writerow(row)

tot21 = sum(r[1] for r in results if r[1])
tot24 = sum(r[2] for r in results if r[2])
print(f"{'region':<6}{'2021':>7}{'2024':>7}{'chg%':>8}   2023(10th/11th)")
for name, v21, v24, pct, c1023, c1123 in results:
    p = f"{pct:+.1f}%" if pct is not None else "  n/a"
    print(f"{name:<6}{(v21 or 0):>7.0f}{(v24 or 0):>7.0f}{p:>8}   {c1023}/{c1123}")
print(f"\nSUM(17 regions) 2021={tot21:,.0f}  2024={tot24:,.0f}  chg={ (tot24/tot21-1)*100:+.1f}%")
print("saved ->", out)
