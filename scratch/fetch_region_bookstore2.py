"""All-region 서점(KSIC G47611, 서적·잡지류 소매업) 사업체수 — 통계청 전국사업체조사 MASTER tables.
  10차 national: DT_1K52D01 (2020~2023) · 11차 national: DT_1K52F01 (2023~2024).
  C1=시도(ALL, incl 전국 합계), C2=산업(G47611), C3=사업체구분 계(0), ITM T1=사업체수.
Output: data/region_bookstore_kosis.csv  (per-region 2021 & 2024 + 2023 continuity)
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, csv

apiKey = get_secret("KOSIS_API_KEY")
CODE = "G47611"

def fetch(tbl, s, e):
    p = {"method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
         "orgId": "101", "tblId": tbl, "prdSe": "Y", "itmId": "T1",
         "objL1": "ALL", "objL2": CODE, "objL3": "0", "startPrdDe": s, "endPrdDe": e}
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req, timeout=40).read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    rows = json.loads(raw)
    if isinstance(rows, dict):
        raise RuntimeError(rows)
    # region_name -> {year: value}
    d = {}
    for r in rows:
        nm = (r.get("C1_NM") or "").replace(" ", "").replace("　", "").strip()
        try:
            d.setdefault(nm, {})[r.get("PRD_DE")] = float(r.get("DT"))
        except (TypeError, ValueError):
            pass
    return d

d10 = fetch("DT_1K52D01", "2020", "2023")
d11 = fetch("DT_1K52F01", "2023", "2024")

regions = sorted(set(d10) | set(d11))
rows_out = []
for nm in regions:
    v2020 = d10.get(nm, {}).get("2020")
    v2021 = d10.get(nm, {}).get("2021")
    v2023a = d10.get(nm, {}).get("2023")
    v2023b = d11.get(nm, {}).get("2023")
    v2024 = d11.get(nm, {}).get("2024")
    base = v2021 or v2020
    pct = (v2024 / base - 1) * 100 if (base and v2024) else None
    rows_out.append([nm, v2020, v2021, v2023a, v2023b, v2024, pct])

# sort: 전국/합계 first, then by pct desc
def keyf(r):
    nm = r[0]
    top = 0 if ("전국" in nm or "계" == nm or "합계" in nm) else 1
    return (top, -(r[6] if r[6] is not None else -999))
rows_out.sort(key=keyf)

out = os.path.join(os.path.dirname(__file__), os.pardir, "data", "region_bookstore_kosis.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["region", "n_2020", "n_2021", "n_2023_10th", "n_2023_11th", "n_2024", "change_2021_2024_pct"])
    for r in rows_out:
        w.writerow(r)

print(f"regions returned: {len(regions)}")
print(f"{'region':<14}{'2021':>7}{'2024':>7}{'chg%':>8}  2023(10/11)")
for nm, v20, v21, v23a, v23b, v24, pct in rows_out:
    p = f"{pct:+.1f}%" if pct is not None else "   n/a"
    print(f"{nm:<14}{(v21 or 0):>7.0f}{(v24 or 0):>7.0f}{p:>8}  {v23a}/{v23b}")
print("saved ->", out)
