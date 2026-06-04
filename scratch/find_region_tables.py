"""Find exact 전국사업체조사 per-region table IDs (사업체구분별) for 10차 & 11차, with region names."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")

def search(term, n=100):
    p = {"method": "getList", "apiKey": apiKey, "searchNm": term, "format": "json",
         "jsonVD": "Y", "startCount": "1", "resultCount": str(n), "sort": "RANK"}
    url = "https://kosis.kr/openapi/statisticsSearch.do?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req).read().decode('utf-8'))

seen = {}
for term in ["산업·사업체구분별 사업체수", "사업체구분별 사업체수 종사자수"]:
    try:
        rows = search(term)
    except Exception as e:
        print("err", e); continue
    if not isinstance(rows, list): continue
    for r in rows:
        tid = r.get("TBL_ID"); nm = r.get("TBL_NM", "")
        if tid and ("사업체구분별" in nm):
            seen[tid] = nm

out = os.path.join(os.path.dirname(__file__), "region_table_ids.txt")
with open(out, "w", encoding="utf-8") as f:
    for tid, nm in sorted(seen.items()):
        f.write(f"{tid}\t{nm}\n")
print("wrote", len(seen), "->", out)
