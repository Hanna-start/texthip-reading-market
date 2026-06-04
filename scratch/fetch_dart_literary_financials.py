"""Extract revenue (매출액) & inventory (재고자산) for NON-LISTED literary publishers
(김영사·민음사·문학동네) by parsing their 감사보고서 documents from DART.

These file 감사보고서 (audit reports), not 사업보고서, so the structured financial API
returns nothing. We fetch document.xml (a zip of DART's table-markup XML) and read the
financial-statement rows directly. For each fiscal year we take 당기(current-year) column.

Output: data/dart_literary_financials.csv
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io
import re
import json
import zipfile
import urllib.request
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"
DATA_DIR = "data"

CORPS = {"김영사": "00409706", "민음사": "00445124", "문학동네": "00676405"}
YEARS = (2023, 2024, 2025)


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def audit_rcept_by_year(corp_code):
    """Map fiscal year -> rcept_no from 외부감사관련(F) disclosures named '감사보고서 (YYYY.12)'."""
    url = (f"{BASE}/list.json?crtfc_key={KEY}&corp_code={corp_code}"
           f"&bgn_de=20230101&end_de=20261231&pblntf_ty=F&page_count=100")
    data = json.loads(http_get(url).decode("utf-8"))
    out = {}
    for it in data.get("list", []):
        nm = it.get("report_nm", "")
        m = re.search(r"감사보고서\s*\((\d{4})\.12\)", nm)
        # exclude 연결감사보고서 to keep separate (individual) statements consistent
        if m and "연결" not in nm:
            out[int(m.group(1))] = it["rcept_no"]
    return out


def get_document_xml(rcept_no):
    raw = http_get(f"{BASE}/document.xml?crtfc_key={KEY}&rcept_no={rcept_no}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    return zf.read(zf.namelist()[0]).decode("utf-8", "replace")


def _num(s):
    s = re.sub(r"<[^>]+>", "", s).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    if not re.fullmatch(r"-?\d+", s):
        return None
    v = int(s)
    return -v if neg else v


def _label(s):
    return re.sub(r"<[^>]+>", "", s).strip()


def extract_current(xml, name_pat, exclude=()):
    """First <TR> whose first cell matches name_pat -> its first numeric cell (당기)."""
    for tr in re.findall(r"<TR[^>]*>.*?</TR>", xml, re.S):
        cells = re.findall(r"<TE[^>]*>(.*?)</TE>", tr, re.S)
        if not cells:
            continue
        label = _label(cells[0])
        if not re.search(name_pat, label):
            continue
        if any(x in label for x in exclude):
            continue
        nums = [n for n in (_num(c) for c in cells[1:]) if n is not None]
        if nums:
            return nums[0]  # 당기 (current year)
    return None


def main():
    rows = []
    for name, code in CORPS.items():
        rmap = audit_rcept_by_year(code)
        for year in YEARS:
            if year not in rmap:
                print(f"  {name} {year}: 감사보고서 없음")
                continue
            xml = get_document_xml(rmap[year])
            rev = extract_current(xml, r"매출액", exclude=("매출원가", "총이익", "매출채권"))
            if rev is None:
                rev = extract_current(xml, r"^[Ⅰ-ⅿⅠ-Ⅹ\.\s]*매출(?!원가|채권|총)", exclude=("원가", "채권", "총이익"))
            inv = extract_current(xml, r"재고자산", exclude=("평가", "충당", "손상", "비용"))
            print(f"  {name} {year}: 매출={rev:,}  재고자산={inv:,}" if rev and inv
                  else f"  {name} {year}: 매출={rev}  재고자산={inv}")
            if rev is not None:
                rows.append({"company": name, "year": year, "metric": "revenue", "value_krw": rev})
            if inv is not None:
                rows.append({"company": name, "year": year, "metric": "inventory", "value_krw": inv})

    df = pd.DataFrame(rows)
    out = os.path.join(DATA_DIR, "dart_literary_financials.csv")
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df)} rows -> {out}")
    if not df.empty:
        piv = df.pivot_table(index="company", columns=["metric", "year"], values="value_krw", aggfunc="first")
        print("\n=== 매출액 / 재고자산 (단위: 억원) ===")
        print((piv / 1e8).round(1).to_string())


if __name__ == "__main__":
    main()
