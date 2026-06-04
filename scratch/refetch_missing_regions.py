"""Re-fetch the regions that came back empty (경기31, 경북37, 경남38), surfacing errors + retry."""
import os, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")
CODE = "G47611"

def call(tbl, c1, s, e, tries=3):
    p = {"method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
         "orgId": "101", "tblId": tbl, "prdSe": "Y", "itmId": "T1",
         "objL1": c1, "objL2": CODE, "objL3": "0", "startPrdDe": s, "endPrdDe": e}
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(p)
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            raw = urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
            if raw.strip().endswith(';'):
                raw = raw.strip()[:-1]
            rows = json.loads(raw)
            if isinstance(rows, dict):
                return f"APIERR {rows}"
            return {r.get("PRD_DE"): r.get("DT") for r in rows}
        except Exception as ex:
            last = str(ex); time.sleep(1.5)
    return f"EXC {last}"

for nn, name in [("31", "경기"), ("37", "경북"), ("38", "경남")]:
    print(f"--- {name} (NN={nn}) ---")
    print(f"  10차 INH_1K52D01_{nn} 2021~2023:", call(f"INH_1K52D01_{nn}", nn, "2021", "2023"))
    print(f"  11차 INH_DT_1K52F01_{nn} 2023~2024:", call(f"INH_DT_1K52F01_{nn}", nn, "2023", "2024"))
