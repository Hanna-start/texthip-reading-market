"""Back-cast an ABSOLUTE monthly search-volume series for '텍스트힙'.

DataLab gives a normalized 0-100 *shape* over time (peak=100). The Search Ad keyword
tool gives the *actual* last-month query count. We anchor the shape to the absolute
level: absolute_t = ratio_t * (V_now / ratio_now), where V_now is the Search Ad count
and ratio_now is the DataLab ratio for the same (current) month.

Run AFTER credentials are set and after fetch_naver_searchad.py has produced
data/naver_searchad_absolute.csv.
"""
import os, sys, json, urllib.request
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CID = get_secret("NAVER_CLIENT_ID")
CSEC = get_secret("NAVER_CLIENT_SECRET")


def datalab_monthly(start, end):
    body = {"startDate": start, "endDate": end, "timeUnit": "month",
            "keywordGroups": [{"groupName": "텍스트힙",
                               "keywords": ["텍스트힙", "text hip", "텍스트 힙"]}]}
    req = urllib.request.Request("https://openapi.naver.com/v1/datalab/search",
                                 data=json.dumps(body).encode())
    req.add_header("X-Naver-Client-Id", CID)
    req.add_header("X-Naver-Client-Secret", CSEC)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())["results"][0]["data"]


def main():
    trend = datalab_monthly("2021-01-01", "2026-06-04")
    df = pd.DataFrame(trend).rename(columns={"period": "month", "ratio": "ratio"})
    # drop the incomplete current month (last bucket) from the anchor choice
    df["month"] = df["month"].str[:7]

    sa_path = "data/naver_searchad_absolute.csv"
    if not os.path.exists(sa_path):
        print(f"Missing {sa_path}. Run fetch_naver_searchad.py first (needs Search Ad keys).")
        print("\nDataLab normalized shape (for reference):")
        print(df.tail(14).to_string(index=False))
        return
    sa = pd.read_csv(sa_path)
    row = sa[sa["keyword"] == "텍스트힙"]
    if row.empty:
        print("'텍스트힙' not in Search Ad CSV."); return
    v_now = float(row.iloc[0]["total"])

    # anchor on the last COMPLETE month (second-to-last bucket; last is partial current month)
    anchor = df.iloc[-2]
    ratio_now = float(anchor["ratio"])
    if ratio_now <= 0:
        print("Anchor ratio is zero; cannot scale."); return
    scale = v_now / ratio_now
    df["abs_volume"] = (df["ratio"] * scale).round().astype(int)

    out = "data/texthip_absolute_volume.csv"
    df[["month", "ratio", "abs_volume"]].to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Anchor: {anchor['month']} ratio={ratio_now:.1f} <- Search Ad {v_now:,.0f}/월  (scale={scale:,.1f})")
    print(f"Saved -> {out}\n")
    peak = df.loc[df["ratio"].idxmax()]
    print(f"추정 절대 검색량 — 피크({peak['month']}): {int(peak['abs_volume']):,}/월")
    print(df[["month", "ratio", "abs_volume"]].tail(14).to_string(index=False))


if __name__ == "__main__":
    main()
