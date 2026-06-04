"""List 외부감사관련 disclosures (감사보고서) for the literary publishers.

Confirms which fiscal years' audit reports (containing financial statements) are
filed with DART, and returns their receipt numbers (rcept_no) for later extraction.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import json
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

KEY = get_secret("DART_API_KEY")
BASE = "https://opendart.fss.or.kr/api"

CORPS = {"김영사": "00409706", "민음사": "00445124", "문학동네": "00676405"}


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def list_disclosures(corp_code):
    # pblntf_ty=F : 외부감사관련 (audit reports). Page through last few years.
    url = (f"{BASE}/list.json?crtfc_key={KEY}&corp_code={corp_code}"
           f"&bgn_de=20220101&end_de=20261231&pblntf_ty=F&page_count=100")
    try:
        return json.loads(http_get(url).decode("utf-8"))
    except Exception as e:
        return {"status": "ERR", "message": str(e)}


def main():
    for name, code in CORPS.items():
        print(f"=== {name} [{code}] — 외부감사관련 공시 ===")
        data = list_disclosures(code)
        if data.get("status") != "000":
            print(f"   status={data.get('status')} {data.get('message')}")
            # Fallback: list ALL disclosure types
            url = (f"{BASE}/list.json?crtfc_key={KEY}&corp_code={code}"
                   f"&bgn_de=20220101&end_de=20261231&page_count=100")
            data = json.loads(http_get(url).decode("utf-8"))
            print(f"   (all types) status={data.get('status')} total={data.get('total_count')}")
        for it in data.get("list", []):
            print(f"   {it.get('rcept_dt')}  {it.get('report_nm'):30s}  rcept_no={it.get('rcept_no')}")
        print()


if __name__ == "__main__":
    main()
