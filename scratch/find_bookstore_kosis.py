"""Find KOSIS tables reporting 사업체수 for 서점/서적 소매업 (bookstore establishments).

Writes a clean UTF-8 summary of candidate tables to scratch/kosis_candidates.txt
so the (mojibake-prone) console is bypassed.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import urllib.parse
import json

apiKey = get_secret("KOSIS_API_KEY")

def search(term, n=30):
    params = {
        "method": "getList", "apiKey": apiKey, "searchNm": term,
        "format": "json", "jsonVD": "Y",
        "startCount": "1", "resultCount": str(n), "sort": "RANK",
    }
    url = "https://kosis.kr/openapi/statisticsSearch.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as r:
        return r.read().decode('utf-8')

terms = [
    "서점업 사업체수",
    "서적 소매업",
    "출판산업 서점",
    "서적 및 문구용품 소매업",
    "콘텐츠산업조사 서점",
]

seen = {}
for term in terms:
    try:
        rows = json.loads(search(term))
    except Exception as e:
        print("parse fail", term, e)
        continue
    if not isinstance(rows, list):
        continue
    for row in rows:
        tid = row.get("TBL_ID")
        if tid and tid not in seen:
            seen[tid] = row

out = os.path.join(os.path.dirname(__file__), "kosis_candidates.txt")
with open(out, "w", encoding="utf-8") as f:
    for tid, row in seen.items():
        f.write(f"ORG_ID  : {row.get('ORG_ID')} ({row.get('ORG_NM')})\n")
        f.write(f"TBL_ID  : {tid}\n")
        f.write(f"TBL_NM  : {row.get('TBL_NM')}\n")
        f.write(f"STAT_NM : {row.get('STAT_NM')}\n")
        f.write(f"PERIOD  : {row.get('STRT_PRD_DE')} ~ {row.get('END_PRD_DE')}\n")
        f.write(f"PATH    : {row.get('MT_ATITLE')}\n")
        f.write(f"LINK    : {row.get('LINK_URL')}\n")
        f.write("-" * 60 + "\n")

print(f"Wrote {len(seen)} candidate tables to {out}")
