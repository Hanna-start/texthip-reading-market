"""Probe 통계청 전국사업체조사 Seoul tables to find the 서적 소매업 industry code
and the correct objL parameter shape.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")

def call(tbl, **extra):
    base = {
        "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": "101", "tblId": tbl, "prdSe": "Y", "newEstPrdCnt": "1",
        "itmId": "ALL",
    }
    base.update(extra)
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(base)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req).read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    return json.loads(raw)

out = os.path.join(os.path.dirname(__file__), "seoul_estab_probe.txt")
combos = [
    {"objL1": "ALL"},
    {"objL1": "ALL", "objL2": "ALL"},
    {"objL1": "ALL", "objL2": "ALL", "objL3": "ALL"},
]
with open(out, "w", encoding="utf-8") as f:
    for tbl in ["INH_DT_1K52F01_11", "INH_1K52D01_11"]:
        for combo in combos:
            f.write("=" * 60 + f"\n{tbl}  {combo}\n" + "=" * 60 + "\n")
            try:
                rows = call(tbl, **combo)
            except Exception as e:
                f.write(f"EXC {e}\n\n"); continue
            if isinstance(rows, dict):
                f.write(f"API MSG: {rows}\n\n"); continue
            # collect industry-ish categories
            c1names = {}
            for r in rows:
                c1names[r.get("C1")] = r.get("C1_NM")
            f.write(f"rows={len(rows)}  distinctC1={len(c1names)}\n")
            book = {k: v for k, v in c1names.items() if v and ("서적" in v or "서점" in v or "책" in v or "도서" in v)}
            f.write(f"BOOK-RELATED C1: {book}\n")
            f.write(f"sample: {json.dumps(rows[0], ensure_ascii=False)}\n\n")
            break  # first working combo per table is enough
print("wrote", out)
