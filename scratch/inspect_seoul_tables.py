"""Inspect Seoul 전국사업체조사 table industry granularity (does it reach 서적 소매업?).
Candidates: INH_DT_1K52F01_11 (11차 2020~2024), INH_1K52D01_11 (10차 2020~2023).
These have 산업(industry) as objL2 typically. We want KSIC 서적 소매업.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")

def probe(tbl):
    params = {
        "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": "101", "tblId": tbl, "prdSe": "Y", "newEstPrdCnt": "1",
        "itmId": "ALL", "objL1": "ALL", "objL2": "ALL", "objL3": "",
    }
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req).read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    return json.loads(raw)

out = os.path.join(os.path.dirname(__file__), "seoul_table_structure.txt")
with open(out, "w", encoding="utf-8") as f:
    for tbl in ["INH_DT_1K52F01_11", "INH_1K52D01_11"]:
        f.write("=" * 60 + f"\nTABLE {tbl}\n" + "=" * 60 + "\n")
        try:
            rows = probe(tbl)
        except Exception as e:
            f.write(f"ERROR {e}\n\n"); continue
        if isinstance(rows, dict):
            f.write(f"API MSG: {rows}\n\n"); continue
        items, c1, c2 = {}, {}, {}
        for r in rows:
            items[r.get("ITM_ID")] = r.get("ITM_NM")
            c1[r.get("C1")] = r.get("C1_NM")
            c2[r.get("C2")] = r.get("C2_NM")
        f.write(f"ITEMS: {items}\n")
        f.write(f"\nC1 ({len(c1)}): {c1}\n")
        f.write(f"\nC2 (industry, {len(c2)}):\n")
        for k, v in c2.items():
            # flag anything book-related
            mark = "  <==" if v and ("서적" in v or "서점" in v or "책" in v) else ""
            f.write(f"  {k}: {v}{mark}\n")
print("wrote", out)
