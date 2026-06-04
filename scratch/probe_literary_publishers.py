"""Probe DART for ADDITIONAL recognizable literary (문학) publishers not yet captured.
Read-only: prints which candidates resolve to a DART corp and whether 2023-2025 audit
reports with parseable revenue exist. Does NOT overwrite the main CSV.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io, re, json, zipfile, urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"

# Recognizable literary fiction / poetry houses to test (beyond what we already have)
CANDIDATES = [
    "문학과지성사", "현대문학", "한겨레출판", "문학수첩", "마음산책", "자음과모음",
    "들녘", "작가정신", "문학세계사", "은행나무", "안온북스", "비채", "교유서가",
    "민음인", "난다", "문예중앙", "위즈덤하우스", "한길사", "휴머니스트", "arte",
    "엘리", "다산책방", "복복서가", "허블", "arte아르테", "내친구의서재",
]

REV_IDS = {"ifrs-full_Revenue", "ifrs_Revenue", "ifrs-full_RevenueFromSaleOfGoods"}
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


def num(s):
    s = re.sub(r"<[^>]+>", "", s).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    if not re.fullmatch(r"-?\d+", s):
        return None
    v = int(s); return -v if neg else v


def audit_map(corp_code):
    url = (f"{BASE}/list.json?crtfc_key={KEY}&corp_code={corp_code}"
           f"&bgn_de=20230101&end_de=20261231&pblntf_ty=F&page_count=100")
    try:
        data = json.loads(http_get(url).decode("utf-8"))
    except Exception:
        return {}
    out = {}
    for it in data.get("list", []):
        m = re.search(r"감사보고서\s*\((\d{4})\.12\)", it.get("report_nm", ""))
        if not m:
            continue
        y = int(m.group(1)); key = "con" if "연결" in it.get("report_nm", "") else "sep"
        out.setdefault(y, {}).setdefault(key, it["rcept_no"])
    return out


def doc_xml(rcept):
    raw = http_get(f"{BASE}/document.xml?crtfc_key={KEY}&rcept_no={rcept}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    return zf.read(zf.namelist()[0]).decode("utf-8", "replace")


def extract(xml, name_pat, exclude=()):
    for tr in re.findall(r"<TR[^>]*>.*?</TR>", xml, re.S):
        cells = re.findall(r"<T[ED][^>]*>(.*?)</T[ED]>", tr, re.S)
        if not cells:
            continue
        label = re.sub(r"<[^>]+>", "", cells[0]).strip()
        if not re.search(name_pat, label) or any(x in label for x in exclude):
            continue
        nums = [n for n in (num(c) for c in cells[1:]) if n is not None and abs(n) >= 1_000_000]
        if nums:
            return nums[0]
    return None


def extract_revenue(xml):
    for pat, exc in [(r"매출액", ("원가", "총이익", "채권", "할인", "에누리")),
                     (r"수익\(매출", ()), (r"영업수익", ("비용",))]:
        v = extract(xml, pat, exc)
        if v is not None and abs(v) >= 100_000_000:
            return v
    return None


def main():
    print("Loading corp list...")
    corps = load_corps()
    by_name = {}
    for c in corps:
        by_name.setdefault(c[1], []).append(c)

    print(f"\n{'후보':16s} {'DART corp':18s} {'외감 보고서 연도':16s} {'매출 파싱(억원)'}")
    print("-" * 78)
    for name in CANDIDATES:
        # exact match first, then contains
        cands = by_name.get(name) or [c for c in corps if name in c[1]]
        if not cands:
            print(f"{name:16s} {'(corp 미발견)':18s}")
            continue
        c = min(cands, key=lambda x: (x[2] == "", len(x[1])))
        corp_code, corp_name, stock = c
        amap = audit_map(corp_code)
        if not amap and not stock:
            print(f"{name:16s} {corp_name[:16]:18s} {'(감사보고서 없음)'}")
            continue
        revs = {}
        for y in YEARS:
            if y not in amap:
                continue
            for key in ("sep", "con"):
                rc = amap[y].get(key)
                if not rc:
                    continue
                try:
                    rv = extract_revenue(doc_xml(rc))
                except Exception:
                    rv = None
                if rv:
                    revs[y] = rv / 1e8
                    break
        yrs = ",".join(str(y) for y in sorted(amap)) if amap else ("상장" if stock else "-")
        revstr = " / ".join(f"{y}:{revs[y]:,.0f}" for y in sorted(revs)) if revs else "(파싱 실패)"
        tag = "  <== 신규 문학후보" if revs else ""
        print(f"{name:16s} {corp_name[:16]:18s} {yrs:16s} {revstr}{tag}")


if __name__ == "__main__":
    main()
