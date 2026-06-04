"""Pull authoritative 서점(서적 및 잡지류 소매업) establishment & revenue series.

Source: 문화체육관광부 「콘텐츠산업조사」 출판산업, KOSIS table DT_113_STBL_1024752
        (국가승인통계). itmId T1=사업체수, T3=매출액(백만원). 2010~2023 annual.
Output: data/bookstore_official_kosis.csv  (one row per year)
Caveat: '서적 및 잡지류 소매업' = ALL bookstores (대형서점·온라인 제외분 포함, but NOT
        independent-only). Authoritative but broader concept than '독립서점'.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, csv

apiKey = get_secret("KOSIS_API_KEY")
TBL = "DT_113_STBL_1024752"
ITM_COUNT = "13103844021T1"   # 사업체수
ITM_REV = "13103844021T3"     # 매출액 (백만원)
CATS = {
    "131028440211.001": "출판산업_합계",
    "131028440211.002002": "일반서적출판업",
    "131028440211.004002": "서적잡지_도매업",
    "131028440211.004003": "서적잡지_소매업(서점)",
    "131028440211.006002": "서적임대업",
}

def fetch(itm):
    params = {
        "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": "113", "tblId": TBL, "prdSe": "Y",
        "startPrdDe": "2010", "endPrdDe": "2023",
        "itmId": itm, "objL1": "ALL", "objL2": "", "objL3": "",
    }
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as r:
        raw = r.read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    return json.loads(raw)

# year -> {label -> {count, rev}}
data = {}
for itm, key in [(ITM_COUNT, "count"), (ITM_REV, "rev")]:
    rows = fetch(itm)
    for row in rows:
        c1, yr = row.get("C1"), row.get("PRD_DE")
        if c1 not in CATS:
            continue
        try:
            val = float(row.get("DT"))
        except (TypeError, ValueError):
            val = None
        data.setdefault(yr, {}).setdefault(CATS[c1], {})[key] = val

years = sorted(data.keys())
out = os.path.join(os.path.dirname(__file__), os.pardir, "data", "bookstore_official_kosis.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    header = ["year"]
    for lab in CATS.values():
        header += [f"{lab}_사업체수", f"{lab}_매출액_백만원"]
    w.writerow(header)
    for yr in years:
        rowvals = [yr]
        for lab in CATS.values():
            d = data[yr].get(lab, {})
            rowvals += [d.get("count"), d.get("rev")]
        w.writerow(rowvals)

# console summary: bookstore retail establishments over time
print("연도 | 서점(서적·잡지 소매업) 사업체수 | 매출액(억원)")
store = "서적잡지_소매업(서점)"
base = None
for yr in years:
    d = data[yr].get(store, {})
    c, rev = d.get("count"), d.get("rev")
    if base is None and c:
        base = c
    pct = f"{(c/base-1)*100:+.0f}%" if (base and c) else ""
    revk = f"{rev/100:,.0f}" if rev else ""   # 백만원 -> 억원
    print(f"{yr} | {c:>8,.0f} ({pct:>6}) | {revk}")
print(f"\nSaved -> {out}")
