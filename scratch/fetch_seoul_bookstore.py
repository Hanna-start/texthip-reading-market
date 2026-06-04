"""Seoul vs national bookstore-ish establishments over time (2012~2023).

Source: 문체부 콘텐츠산업조사, KOSIS DT_113_STBL_1025636 (출판산업 지역별 업종별 사업체 수).
  C1 = 지역 (합계=.001, 서울=.002), C2 = 업종그룹:
    .002001 출판업 소계 / .003001 인쇄업 / .004001 출판도소매업 소계 /
    .005001 온라인 소계 / .006001 서적임대업 소계
  We take .004001 출판도소매업 = offline 서점 + 책 도매 (best available 'bookstore' proxy
  at regional level; pure retail-only is not separated in this table).
Output: data/seoul_bookstore_official.csv
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request, urllib.parse, json, csv

apiKey = get_secret("KOSIS_API_KEY")
TBL = "DT_113_STBL_1025636"
REGIONS = {"131021236211.001": "전국", "131021236211.002": "서울"}
CATS = {
    "131021236212.002001": "출판업",
    "131021236212.004001": "출판도소매업(서점)",
    "131021236212.005001": "온라인유통",
}

def fetch_year(c2):
    params = {
        "method": "getList", "apiKey": apiKey, "format": "json", "jsonVD": "Y",
        "orgId": "113", "tblId": TBL, "prdSe": "Y",
        "startPrdDe": "2012", "endPrdDe": "2023",
        "itmId": "13103123621T1", "objL1": "ALL", "objL2": c2, "objL3": "",
    }
    url = "https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req).read().decode('utf-8')
    if raw.strip().endswith(';'):
        raw = raw.strip()[:-1]
    return json.loads(raw)

# data[year][region][catlabel] = count
data = {}
for c2, lab in CATS.items():
    rows = fetch_year(c2)
    if isinstance(rows, dict):
        print("WARN", lab, rows); continue
    for r in rows:
        c1, yr = r.get("C1"), r.get("PRD_DE")
        if c1 not in REGIONS:
            continue
        try:
            v = float(r.get("DT"))
        except (TypeError, ValueError):
            v = None
        data.setdefault(yr, {}).setdefault(REGIONS[c1], {})[lab] = v

years = sorted(data.keys())
out = os.path.join(os.path.dirname(__file__), os.pardir, "data", "seoul_bookstore_official.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["year", "전국_서점", "서울_서점", "서울_점유율(%)",
                "전국_출판업", "서울_출판업"])
    for yr in years:
        nat = data[yr].get("전국", {})
        seo = data[yr].get("서울", {})
        ns, ss = nat.get("출판도소매업(서점)"), seo.get("출판도소매업(서점)")
        share = f"{ss/ns*100:.1f}" if (ns and ss) else ""
        w.writerow([yr, ns, ss, share, nat.get("출판업"), seo.get("출판업")])

print("연도 | 전국 서점 | 서울 서점 | 서울점유율")
base_s = None
for yr in years:
    nat = data[yr].get("전국", {}); seo = data[yr].get("서울", {})
    ns, ss = nat.get("출판도소매업(서점)"), seo.get("출판도소매업(서점)")
    if base_s is None and ss: base_s = ss
    pct = f"{(ss/base_s-1)*100:+.0f}%" if (base_s and ss) else ""
    share = f"{ss/ns*100:.1f}%" if (ns and ss) else ""
    print(f"{yr} | {ns:>7,.0f} | {ss:>6,.0f} ({pct:>6}) | {share}")
print("saved ->", out)
