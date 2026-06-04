"""Seoul 서적 및 잡지류 소매업 (KSIC G47611, '서점') 사업체수 2020~2024 — 통계청 전국사업체조사.
Combine 10차 table (INH_1K52D01_11, 2020~2023) + 11차 table (INH_DT_1K52F01_11, 2023~2024).
C1=서울(11), C2=industry, C3=사업체구분 계(0), ITM T1=사업체수.
Output: data/seoul_bookstore_kosis.csv  (also pulls G4761 incl. stationery for comparison)
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, csv

apiKey = get_secret("KOSIS_API_KEY")

def call(tbl, code, s, e):
    p = {"method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
         "orgId": "101", "tblId": tbl, "prdSe": "Y", "itmId": "T1",
         "objL1": "11", "objL2": code, "objL3": "0",
         "startPrdDe": s, "endPrdDe": e}
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req).read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    rows = json.loads(raw)
    out = {}
    if isinstance(rows, list):
        for r in rows:
            try:
                out[r.get("PRD_DE")] = float(r.get("DT"))
            except (TypeError, ValueError):
                pass
    return out

TBL10, TBL11 = "INH_1K52D01_11", "INH_DT_1K52F01_11"
results = {}
for code, label in [("G47611", "서적·잡지류 소매업(서점)"), ("G4761", "서적·문구용품 소매업")]:
    s10 = call(TBL10, code, "2020", "2023")   # 10차
    s11 = call(TBL11, code, "2023", "2024")    # 11차
    merged = {}
    for y in ["2020", "2021", "2022"]:
        if y in s10: merged[y] = s10[y]
    for y in ["2023", "2024"]:
        if y in s11: merged[y] = s11[y]
    results[label] = {"merged": merged, "y2023_10th": s10.get("2023"), "y2023_11th": s11.get("2023")}

out = os.path.join(os.path.dirname(__file__), os.pardir, "data", "seoul_bookstore_kosis.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    labels = list(results.keys())
    w.writerow(["year"] + labels)
    for y in ["2020", "2021", "2022", "2023", "2024"]:
        w.writerow([y] + [results[l]["merged"].get(y) for l in labels])

for label, d in results.items():
    print(f"\n=== 서울 {label} 사업체수 (전국사업체조사) ===")
    m = d["merged"]; base = m.get("2020")
    for y in ["2020", "2021", "2022", "2023", "2024"]:
        v = m.get(y)
        pct = f"{(v/base-1)*100:+.1f}%" if (base and v) else ""
        print(f"  {y}: {v:>6,.0f}  ({pct})" if v else f"  {y}:    n/a")
    print(f"  [2023 연속성 점검] 10차={d['y2023_10th']}  vs  11차={d['y2023_11th']}")
print("\nsaved ->", out)
