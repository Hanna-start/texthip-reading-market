"""Inspect structure of 문체부 콘텐츠산업조사 출판산업 tables: item codes & 업종 categories.

Target tables (ORG 113):
  DT_113_STBL_1024752  출판산업 사업체 및 종사자당 평균매출액 현황 (2010~2023)
  DT_113_STBL_1025636  출판산업 지역별 업종별 사업체 수 현황 (2012~2023)
  DT_113_STBL_1023464  출판산업 총괄 (2005~2023)
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, re

apiKey = get_secret("KOSIS_API_KEY")

def fetch(tbl, org="113", **kw):
    params = {
        "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": org, "tblId": tbl, "prdSe": "Y", "newEstPrdCnt": "1",
        "itmId": "ALL", "objL1": "ALL", "objL2": "", "objL3": "",
    }
    params.update(kw)
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as r:
        raw = r.read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    return json.loads(raw)

out = os.path.join(os.path.dirname(__file__), "publishing_table_structure.txt")
with open(out, "w", encoding="utf-8") as f:
    for tbl in ["DT_113_STBL_1024752", "DT_113_STBL_1025636", "DT_113_STBL_1023464"]:
        f.write("=" * 70 + "\nTABLE: " + tbl + "\n" + "=" * 70 + "\n")
        try:
            rows = fetch(tbl)
        except Exception as e:
            f.write(f"ERROR: {e}\n\n")
            continue
        if isinstance(rows, dict):
            f.write(f"API MSG: {rows}\n\n")
            continue
        items, cats = {}, {}
        for row in rows:
            items[row.get("ITM_ID")] = row.get("ITM_NM")
            cats[row.get("C1")] = row.get("C1_NM")
        f.write("ITEMS (itmId):\n")
        for k, v in items.items():
            f.write(f"  {k}: {v}\n")
        f.write("CATEGORIES (objL1 / C1):\n")
        for k, v in cats.items():
            f.write(f"  {k}: {v}\n")
        f.write(f"sample row: {json.dumps(rows[0], ensure_ascii=False)}\n\n")

print("Wrote structure to", out)
