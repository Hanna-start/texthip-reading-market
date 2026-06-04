"""Build a revenue-ranked table of representative Korean publishers from DART.

DART has no clean "all publishers in industry X" endpoint for non-listed firms, so we
use a broad CURATED list spanning segments (literary/general, education, children,
comics/webtoon, religious, retail). For each:
  - listed  -> structured financial API (fnlttSinglAcntAll)
  - non-listed (외감) -> parse the 감사보고서 document (document.xml)
Outputs data/dart_all_publishers.csv and prints a table sorted by latest revenue.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io, re, json, zipfile, urllib.request
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"

# (search_name, segment, stock_code or "")
TARGETS = [
    # 문학/일반 단행본
    ("민음사", "문학/일반", ""), ("김영사", "문학/일반", ""), ("문학동네", "문학/일반", ""),
    ("창비", "문학/일반", ""), ("문학과지성사", "문학/일반", ""), ("열린책들", "문학/일반", ""),
    ("은행나무", "문학/일반", ""), ("한길사", "문학/일반", ""), ("위즈덤하우스", "문학/일반", ""),
    ("다산북스", "문학/일반", ""), ("시공사", "문학/일반", ""), ("알에이치코리아", "문학/일반", ""),
    ("쌤앤파커스", "문학/일반", ""), ("인플루엔셜", "문학/일반", ""), ("해냄출판사", "문학/일반", ""),
    ("사계절출판사", "문학/일반", ""), ("휴머니스트", "문학/일반", ""), ("청림출판", "문학/일반", ""),
    ("북이십일", "문학/일반", ""),
    ("교보문고", "도서소매", ""), ("예스이십사", "도서소매", "053280"),
    # 실용/IT
    ("도서출판길벗", "실용/IT", ""), ("한빛미디어", "실용/IT", ""), ("영진닷컴", "실용/IT", ""),
    # 아동
    ("비룡소", "아동", ""), ("책읽는곰", "아동", ""),
    ("삼성출판사", "아동", "068290"), ("예림당", "아동", "036000"),
    # 만화/웹툰/라이트노벨
    ("학산문화사", "만화/웹툰", ""), ("서울문화사", "만화/웹툰", ""), ("대원씨아이", "만화/웹툰", ""),
    ("디앤씨미디어", "만화/웹툰", "263720"), ("대원미디어", "만화/웹툰", "048910"),
    ("미스터블루", "만화/웹툰", "207760"), ("키다리스튜디오", "만화/웹툰", "020120"),
    # 종교
    ("두란노", "종교", ""), ("생명의말씀사", "종교", ""), ("규장", "종교", ""),
    # 교육 (대형)
    ("천재교육", "교육", ""), ("교원", "교육", ""),
    ("동아출판", "교육", ""), ("좋은책신사고", "교육", ""), ("지학사", "교육", ""),
    ("와이비엠", "교육", ""), ("웅진씽크빅", "교육", "095720"),
    ("NE능률", "교육", "053290"), ("비상교육", "교육", "100220"),
    ("대교", "교육", "019680"), ("메가스터디교육", "교육", "215200"),
]

REV_NAMES = {"매출액", "수익(매출액)", "영업수익", "매출"}
REV_IDS = {"ifrs-full_Revenue", "ifrs_Revenue", "ifrs-full_RevenueFromSaleOfGoods"}
INV_IDS = {"ifrs-full_Inventories", "ifrs_Inventories"}
YEARS = (2023, 2024, 2025)


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def load_corps():
    raw = http_get(f"{BASE}/corpCode.xml?crtfc_key={KEY}")
    import xml.etree.ElementTree as ET
    zf = zipfile.ZipFile(io.BytesIO(raw))
    root = ET.fromstring(zf.read(zf.namelist()[0]).decode("utf-8"))
    out = []
    for el in root.iter("list"):
        out.append((el.findtext("corp_code").strip(),
                    (el.findtext("corp_name") or "").strip(),
                    (el.findtext("stock_code") or "").strip()))
    return out


def resolve(corps, name, stock):
    if stock:
        for c in corps:
            if c[2] == stock:
                return c
    exact = [c for c in corps if c[1] == name]
    if exact:
        return min(exact, key=lambda c: (c[2] == "", len(c[1])))  # prefer listed, then short
    sub = [c for c in corps if name in c[1]]
    if sub:
        return min(sub, key=lambda c: (c[2] == "", len(c[1])))
    return None


def num(s):
    s = re.sub(r"<[^>]+>", "", s).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    if not re.fullmatch(r"-?\d+", s):
        return None
    v = int(s); return -v if neg else v


# --- listed: structured API ---
def fin_listed(corp_code, year):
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
        for it in data.get("list", []):
            nm = (it.get("account_nm") or "").strip(); aid = (it.get("account_id") or "").strip()
            sj = it.get("sj_div", ""); amt = num(it.get("thstrm_amount") or "")
            if amt is None:
                continue
            if rev is None and (aid in REV_IDS or (nm in REV_NAMES and sj in ("IS", "CIS"))):
                rev = amt
            if inv is None and (aid in INV_IDS or (nm == "재고자산" and sj == "BS")):
                inv = amt
        if rev or inv:
            return rev, inv
    return None, None


# --- non-listed: audit report parsing ---
def audit_map(corp_code):
    """year -> {'sep': rcept(별도/일반 감사보고서), 'con': rcept(연결감사보고서)}."""
    url = (f"{BASE}/list.json?crtfc_key={KEY}&corp_code={corp_code}"
           f"&bgn_de=20230101&end_de=20261231&pblntf_ty=F&page_count=100")
    try:
        data = json.loads(http_get(url).decode("utf-8"))
    except Exception:
        return {}
    out = {}
    for it in data.get("list", []):
        nm = it.get("report_nm", "")
        m = re.search(r"감사보고서\s*\((\d{4})\.12\)", nm)
        if not m:
            continue
        y = int(m.group(1))
        key = "con" if "연결" in nm else "sep"
        out.setdefault(y, {}).setdefault(key, it["rcept_no"])
    return out


def doc_xml(rcept):
    raw = http_get(f"{BASE}/document.xml?crtfc_key={KEY}&rcept_no={rcept}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    return zf.read(zf.namelist()[0]).decode("utf-8", "replace")


def extract(xml, name_pat, exclude=()):
    for tr in re.findall(r"<TR[^>]*>.*?</TR>", xml, re.S):
        # DART markup varies by company: cells are <TE> in some, <TD> in others.
        cells = re.findall(r"<T[ED][^>]*>(.*?)</T[ED]>", tr, re.S)
        if not cells:
            continue
        label = re.sub(r"<[^>]+>", "", cells[0]).strip()
        if not re.search(name_pat, label) or any(x in label for x in exclude):
            continue
        # Skip small integers (footnote/주석 reference columns like "24", "3,5,36");
        # real KRW amounts are always >= ~1백만원.
        nums = [n for n in (num(c) for c in cells[1:]) if n is not None and abs(n) >= 1_000_000]
        if nums:
            return nums[0]
    return None


def extract_revenue(xml):
    for pat, exc in [(r"매출액", ("원가", "총이익", "채권", "할인", "에누리")),
                     (r"수익\(매출", ()),
                     (r"영업수익", ("비용",)),
                     (r"^\s*[ⅠⅡⅢIVX\.\s]*매출(?!원가|채권|총|할인|에누리)", ("원가", "채권"))]:
        v = extract(xml, pat, exc)
        if v is not None and abs(v) >= 100_000_000:  # >= 1억, guards mis-parsed tiny rows
            return v
    return None


def fin_nonlisted(corp_code):
    amap = audit_map(corp_code)
    res = {}
    for y in YEARS:
        if y not in amap:
            continue
        rev = inv = None
        for key in ("sep", "con"):  # prefer separate, fall back to consolidated
            rcept = amap[y].get(key)
            if not rcept:
                continue
            try:
                xml = doc_xml(rcept)
            except Exception:
                continue
            if rev is None:
                rev = extract_revenue(xml)
            if inv is None:
                inv = extract(xml, r"재고자산", ("평가", "충당", "손상", "비용"))
            if rev is not None:
                break
        res[y] = (rev, inv)
    return res


def main():
    print("Loading corp list...")
    corps = load_corps()
    rows = []
    for name, seg, stock in TARGETS:
        c = resolve(corps, name, stock)
        if not c:
            print(f"  ? {name}: corp not found")
            continue
        corp_code, corp_name, stock_code = c
        rec = {"search": name, "company": corp_name, "segment": seg,
               "listed": "상장" if stock_code else "비상장"}
        if stock_code:
            for y in YEARS:
                rev, inv = fin_listed(corp_code, y)
                rec[f"rev_{y}"] = rev; rec[f"inv_{y}"] = inv
        else:
            r = fin_nonlisted(corp_code)
            for y in YEARS:
                rev, inv = r.get(y, (None, None))
                rec[f"rev_{y}"] = rev; rec[f"inv_{y}"] = inv
        latest = rec.get("rev_2024") or rec.get("rev_2025") or rec.get("rev_2023")
        rec["rev_latest"] = latest
        print(f"  {name:12s}[{rec['listed']}] 2023={rec.get('rev_2023')} 2024={rec.get('rev_2024')} 2025={rec.get('rev_2025')}")
        rows.append(rec)

    df = pd.DataFrame(rows)
    df.to_csv("data/dart_all_publishers.csv", index=False, encoding="utf-8-sig")
    show = df.dropna(subset=["rev_latest"]).sort_values("rev_latest", ascending=False)
    print("\n================= 매출액 순위 (억원, 2024 기준 / 없으면 최신) =================")
    print(f"{'순위':>3} {'출판사':14s} {'구분':5s} {'세그먼트':10s} {'2023':>8s} {'2024':>8s} {'2025':>8s}")
    for i, (_, r) in enumerate(show.iterrows(), 1):
        def b(v): return f"{v/1e8:,.0f}" if pd.notna(v) else "  -"
        print(f"{i:>3} {r['company'][:14]:14s} {r['listed']:5s} {r['segment']:10s} "
              f"{b(r['rev_2023']):>8s} {b(r['rev_2024']):>8s} {b(r['rev_2025']):>8s}")
    print("\n단위: 억원 · 출처: DART (상장=정기보고서, 비상장=감사보고서 파싱) · 연결우선")
    print("missing(데이터 없음):", list(df[df['rev_latest'].isna()]['search']))


if __name__ == "__main__":
    main()
