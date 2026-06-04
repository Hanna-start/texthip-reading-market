"""Inspect DT_113_STBL_1025636 (출판산업 지역별 업종별 사업체 수) — find Seoul + 서점 codes."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")

params = {
    "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
    "orgId": "113", "tblId": "DT_113_STBL_1025636", "prdSe": "Y", "newEstPrdCnt": "1",
    "itmId": "ALL", "objL1": "ALL", "objL2": "ALL", "objL3": "",
}
url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(params)
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
raw = urllib.request.urlopen(req).read().decode('utf-8')
if raw.strip().endswith(';'):
    raw = raw.strip()[:-1]
rows = json.loads(raw)

out = os.path.join(os.path.dirname(__file__), "regional_table_structure.txt")
with open(out, "w", encoding="utf-8") as f:
    if isinstance(rows, dict):
        f.write(f"API MSG: {rows}\n")
    else:
        items, c1, c2 = {}, {}, {}
        for r in rows:
            items[r.get("ITM_ID")] = r.get("ITM_NM")
            c1[r.get("C1")] = r.get("C1_NM")
            c2[r.get("C2")] = r.get("C2_NM")
        f.write("ITEMS:\n")
        for k, v in items.items():
            f.write(f"  {k}: {v}\n")
        f.write("\nC1 (objL1):\n")
        for k, v in c1.items():
            f.write(f"  {k}: {v}\n")
        f.write("\nC2 (objL2):\n")
        for k, v in c2.items():
            f.write(f"  {k}: {v}\n")
        f.write(f"\nsample: {json.dumps(rows[0], ensure_ascii=False)}\n")
print("wrote", out, "rows:", len(rows) if isinstance(rows, list) else rows)
