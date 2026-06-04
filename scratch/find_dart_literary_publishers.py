"""Probe DART for NON-LISTED literary/trade publishers (외부감사 대상 법인).

Listed publishers are mostly education/webtoon firms — not the literary trade market.
Non-listed publishers above the external-audit threshold also file with DART. This script
(1) searches the corpCode map by name, and (2) tests whether structured financials
(fnlttSinglAcntAll) are retrievable for them.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import io
import json
import zipfile
import urllib.request
import xml.etree.ElementTree as ET

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"

# Names to search for (substring match against corp_name).
TARGETS = ["김영사", "민음사", "문학동네"]


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def load_corp_list():
    raw = http_get(f"{BASE}/corpCode.xml?crtfc_key={KEY}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    root = ET.fromstring(zf.read(zf.namelist()[0]).decode("utf-8"))
    out = []
    for el in root.iter("list"):
        out.append({
            "corp_code": (el.findtext("corp_code") or "").strip(),
            "corp_name": (el.findtext("corp_name") or "").strip(),
            "stock_code": (el.findtext("stock_code") or "").strip(),
            "modify_date": (el.findtext("modify_date") or "").strip(),
        })
    return out


def probe_financials(corp_code):
    """Return which (year, fs_div) combos yield structured data."""
    hits = []
    for year in (2024, 2023):
        for fs in ("OFS", "CFS"):
            url = (f"{BASE}/fnlttSinglAcntAll.json?crtfc_key={KEY}&corp_code={corp_code}"
                   f"&bsns_year={year}&reprt_code=11011&fs_div={fs}")
            try:
                data = json.loads(http_get(url).decode("utf-8"))
            except Exception as e:
                continue
            st = data.get("status")
            if st == "000":
                hits.append((year, fs, len(data.get("list", []))))
    return hits


def main():
    print("Loading DART corp list (all filers incl. non-listed 외감)...")
    corps = load_corp_list()
    print(f"  total filers in DART: {len(corps)}\n")

    for target in TARGETS:
        matches = [c for c in corps if target in c["corp_name"]]
        print(f"=== '{target}' — {len(matches)} match(es) ===")
        # Prefer exact-ish publisher entities; show all
        for c in matches:
            listed = f"상장({c['stock_code']})" if c["stock_code"] else "비상장"
            print(f"  · {c['corp_name']}  [{c['corp_code']}] {listed}  (mod {c['modify_date']})")
        # Probe financials for the most likely entity (shortest name containing target)
        if matches:
            best = sorted(matches, key=lambda c: len(c["corp_name"]))[0]
            print(f"  -> probing financials for: {best['corp_name']} [{best['corp_code']}]")
            hits = probe_financials(best["corp_code"])
            if hits:
                print(f"     ✓ structured financials AVAILABLE: {hits}")
            else:
                print(f"     ✗ no structured 사업보고서 financials (likely files 감사보고서 only)")
        print()


if __name__ == "__main__":
    main()
