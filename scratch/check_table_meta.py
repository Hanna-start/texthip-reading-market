"""Fetch KOSIS metadata/footnotes for DT_113_STBL_1024752 to explain the 2021/2023 jumps."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json

apiKey = get_secret("KOSIS_API_KEY")

def meta(meta_type):
    params = {
        "method": "getMeta", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": "113", "tblId": "DT_113_STBL_1024752", "type": meta_type,
    }
    url = "https://kosis.kr/openapi/statisticsData.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as r:
        return r.read().decode('utf-8')

out = os.path.join(os.path.dirname(__file__), "table_meta.txt")
with open(out, "w", encoding="utf-8") as f:
    for t in ["TBL", "ITM", "OBJ"]:
        f.write("=" * 60 + f"\nMETA type={t}\n" + "=" * 60 + "\n")
        try:
            f.write(meta(t)[:4000] + "\n\n")
        except Exception as e:
            f.write(f"ERROR {e}\n\n")
print("wrote", out)
