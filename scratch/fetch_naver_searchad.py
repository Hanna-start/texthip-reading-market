"""Pull ABSOLUTE monthly search volumes from the Naver Search Ad API (keywordstool).

Unlike DataLab (which returns a 0-100 normalized *shape*), the Search Ad keyword tool
returns the *actual* last-30-day search counts (PC + mobile) for each keyword — letting us
anchor the true scale of '텍스트힙' vs '독립출판' / '독립서점' etc.

CAVEAT: keywordstool returns only the **latest month** estimate, not a historical series.
We combine this absolute anchor with the DataLab normalized trend elsewhere to back-cast a
full absolute time series.

Auth is a DIFFERENT system from DataLab. Get the 3 values from
https://manage.searchad.naver.com  ->  도구 > API 사용 관리:
  NAVER_AD_API_KEY      액세스 라이선스 (access license)
  NAVER_AD_SECRET_KEY   비밀키 (secret key)
  NAVER_AD_CUSTOMER_ID  CUSTOMER_ID (account id, digits)
Add them to .secrets.env, then run this script.
"""
import os, sys, time, hmac, hashlib, base64, json, urllib.request, urllib.parse
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "https://api.searchad.naver.com"
API_KEY = get_secret("NAVER_AD_API_KEY")
SECRET_KEY = get_secret("NAVER_AD_SECRET_KEY")
CUSTOMER_ID = get_secret("NAVER_AD_CUSTOMER_ID")

# Keywords to anchor. Search Ad strips spaces and is case-insensitive; keep <= 5 per call.
KEYWORDS = [
    "텍스트힙", "독립출판", "독립서점", "북스타그램", "동네서점",
    "민음사", "문학동네", "세계문학전집", "시집", "독서모임",
]


def signature(ts, method, uri):
    msg = f"{ts}.{method}.{uri}"
    dig = hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).digest()
    return base64.b64encode(dig).decode()


def keywordstool(hint_keywords):
    uri = "/keywordstool"
    ts = str(int(time.time() * 1000))
    qs = urllib.parse.urlencode({"hintKeywords": ",".join(hint_keywords), "showDetail": "1"})
    url = f"{BASE}{uri}?{qs}"
    req = urllib.request.Request(url)
    req.add_header("X-Timestamp", ts)
    req.add_header("X-API-KEY", API_KEY)
    req.add_header("X-Customer", str(CUSTOMER_ID))
    req.add_header("X-Signature", signature(ts, "GET", uri))
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def to_int(v):
    # API returns "< 10" for very low volumes
    if isinstance(v, str):
        v = v.replace("<", "").replace(",", "").strip()
        try:
            return int(v)
        except ValueError:
            return 5  # midpoint stand-in for "< 10"
    return int(v) if v is not None else 0


def main():
    rows = []
    seen = set()
    for kw in KEYWORDS:
        try:
            data = keywordstool([kw])
        except Exception as e:
            print(f"  ! {kw}: {e}")
            continue
        for item in data.get("keywordList", []):
            rel = item.get("relKeyword", "")
            # keep only our exact hint keywords (the API also returns related suggestions)
            if rel != kw or rel in seen:
                continue
            seen.add(rel)
            pc = to_int(item.get("monthlyPcQcCnt"))
            mo = to_int(item.get("monthlyMobileQcCnt"))
            rows.append({"keyword": rel, "pc": pc, "mobile": mo, "total": pc + mo,
                         "comp_idx": item.get("compIdx", "")})
            print(f"  {rel:14s} PC={pc:>8,} MOBILE={mo:>8,} TOTAL={pc+mo:>9,}")
        time.sleep(0.3)

    if not rows:
        print("No data. Check credentials.")
        return
    df = pd.DataFrame(rows).sort_values("total", ascending=False)
    out = "data/naver_searchad_absolute.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"\nSaved -> {out}")
    print("\n절대 월간 검색량 (최근 1개월, PC+모바일):")
    for _, r in df.iterrows():
        print(f"  {r['keyword']:14s} {r['total']:>9,}  (경쟁도 {r['comp_idx']})")


if __name__ == "__main__":
    main()
