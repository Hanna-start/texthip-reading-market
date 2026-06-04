"""Fetch listed publishers' revenue (매출액) and inventory (재고자산) from DART.

Adds a corporate ground-truth layer (call it L0) far stronger than salesPoint or
search trends: actual audited financials of listed book/education/webnovel publishers.

Output: data/dart_publisher_financials.csv  (long form: company, segment, year, metric, value_krw)
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io
import json
import zipfile
import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"
DATA_DIR = "data"

# Curated listed publishers (stock_code -> name, segment).
PUBLISHERS = {
    "095720": ("웅진씽크빅", "종합/교육"),
    "068290": ("삼성출판사", "아동"),
    "036000": ("예림당", "아동"),
    "263720": ("디앤씨미디어", "웹소설/라이트노벨"),
    "048910": ("대원미디어", "만화/IP"),
    "207760": ("미스터블루", "웹툰/만화"),
    "020120": ("키다리스튜디오", "웹툰"),
    "053290": ("NE능률", "교육"),
    "100220": ("비상교육", "교육"),
    "053280": ("예스24", "도서소매(참고)"),
}

REV_NAMES = {"매출액", "수익(매출액)", "영업수익", "매출", "매출및지분법손익"}
INV_NAMES = {"재고자산"}
# IFRS taxonomy ids are the most robust match across companies.
REV_IDS = {"ifrs-full_Revenue", "ifrs_Revenue", "ifrs-full_RevenueFromSaleOfGoods"}
INV_IDS = {"ifrs-full_Inventories", "ifrs_Inventories"}
# Sub-account names to SUM when no single total inventory line exists.
INV_SUB_NAMES = {"상품", "제품", "재공품", "원재료", "저장품", "미착품", "반제품", "미착상품"}


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def load_corp_map():
    """stock_code -> corp_code via DART corpCode.xml.zip."""
    raw = http_get(f"{BASE}/corpCode.xml?crtfc_key={KEY}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    xml = zf.read(zf.namelist()[0]).decode("utf-8")
    root = ET.fromstring(xml)
    m = {}
    for el in root.iter("list"):
        stock = (el.findtext("stock_code") or "").strip()
        if stock:
            m[stock] = (el.findtext("corp_code").strip(), el.findtext("corp_name").strip())
    return m


def to_num(s):
    if s in (None, "", "-"):
        return None
    s = s.replace(",", "").strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        v = float(s)
        return -v if neg else v
    except ValueError:
        return None


def fetch_year(corp_code, year):
    """Return (revenue, inventory) for one company/year (annual report).
    Tries consolidated (CFS) then separate (OFS)."""
    for fs in ("CFS", "OFS"):
        url = (f"{BASE}/fnlttSinglAcntAll.json?crtfc_key={KEY}&corp_code={corp_code}"
               f"&bsns_year={year}&reprt_code=11011&fs_div={fs}")
        try:
            data = json.loads(http_get(url).decode("utf-8"))
        except Exception:
            continue
        if data.get("status") != "000":
            continue
        rev = inv = None
        inv_sub = 0.0
        has_sub = False
        for it in data.get("list", []):
            nm = (it.get("account_nm") or "").strip()
            aid = (it.get("account_id") or "").strip()
            sj = it.get("sj_div", "")
            amt = to_num(it.get("thstrm_amount"))
            if amt is None:
                continue
            # revenue: id first, then name (IS/CIS only)
            if rev is None and (aid in REV_IDS or (nm in REV_NAMES and sj in ("IS", "CIS"))):
                rev = amt
            # inventory total: id first, then name (BS only)
            if inv is None and (aid in INV_IDS or (nm in INV_NAMES and sj == "BS")):
                inv = amt
            # inventory sub-accounts (fallback) — only on BS
            if sj == "BS" and nm in INV_SUB_NAMES:
                inv_sub += amt
                has_sub = True
        if inv is None and has_sub:
            inv = inv_sub
        if rev is not None or inv is not None:
            return rev, inv, fs
    return None, None, None


def main():
    print("Loading DART corp code map...")
    corp_map = load_corp_map()
    rows = []
    for stock, (name, seg) in PUBLISHERS.items():
        if stock not in corp_map:
            print(f"  ! {name} ({stock}) not found in corp map — skipping")
            continue
        corp_code, corp_name = corp_map[stock]
        for year in (2023, 2024, 2025):
            rev, inv, fs = fetch_year(corp_code, year)
            print(f"  {name:10s} {year} [{fs}]  매출={rev}  재고={inv}")
            if rev is not None:
                rows.append({"company": name, "segment": seg, "year": year,
                             "metric": "revenue", "value_krw": rev, "fs": fs})
            if inv is not None:
                rows.append({"company": name, "segment": seg, "year": year,
                             "metric": "inventory", "value_krw": inv, "fs": fs})

    df = pd.DataFrame(rows)
    out = os.path.join(DATA_DIR, "dart_publisher_financials.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df)} rows -> {out}")

    if not df.empty:
        piv = df.pivot_table(index=["company", "segment"], columns=["metric", "year"],
                             values="value_krw", aggfunc="first")
        # to 억원
        piv = (piv / 1e8).round(0)
        print("\n=== 매출액 / 재고자산 (단위: 억원) ===")
        print(piv.to_string())


if __name__ == "__main__":
    main()
