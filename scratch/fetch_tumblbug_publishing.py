"""Full census of Tumblbug '출판'(publication) crowdfunding projects.

Endpoint discovered by reverse-engineering the SPA bundle:
  GET https://tumblbug.com/api/v2/projects?page={n}&category=publication&sort=recent
  -> body.result.{total,totalPages,pageSize,contents[]}
The feed is grouped by state (ongoing -> succeeded -> failed/cancelled), NOT date-sorted,
so we must paginate ALL pages and bucket by fundingStartDate ourselves.

Per project we keep: id, title, subcategory, state, amount(모금액), percentage(달성률),
pledgedCount(후원자수), fundingStartDate, endDate. Read-only; polite delay + retries.
Output: data/tumblbug_publication_raw.csv
"""
import os, sys, time, json, urllib.request
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = "https://tumblbug.com/api/v2/projects"
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
OUT = "data/tumblbug_publication_raw.csv"
KEEP = ["id", "title", "categoryName", "subCategoryId", "state", "amount",
        "percentage", "pledgedCount", "fundingStartDate", "endDate",
        "isSucceeded", "isEnded", "type"]


def get(page, retries=4):
    url = f"{BASE}?page={page}&category=publication&sort=recent"
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))["body"]["result"]
        except Exception as e:
            if i == retries - 1:
                print(f"  ! page {page} failed: {e}")
                return None
            time.sleep(1.5 * (i + 1))
    return None


def main():
    first = get(1)
    if not first:
        print("Cannot reach API."); return
    total_pages = first["totalPages"]
    total = first["total"]
    print(f"category=publication: total={total:,} projects, {total_pages} pages")

    rows = []
    def absorb(result):
        for c in result["contents"]:
            rows.append({k: c.get(k) for k in KEEP})
    absorb(first)

    for pg in range(2, total_pages + 1):
        res = get(pg)
        if res:
            absorb(res)
        if pg % 50 == 0:
            print(f"  ...page {pg}/{total_pages}  collected={len(rows):,}")
        time.sleep(0.12)

    df = pd.DataFrame(rows).drop_duplicates(subset="id")
    os.makedirs("data", exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(df):,} unique projects -> {OUT}")

    # quick yearly peek
    df["year"] = pd.to_datetime(df["fundingStartDate"], errors="coerce").dt.year
    g = df.groupby("year").agg(projects=("id", "count"),
                               succeeded=("isSucceeded", "sum"),
                               pledged_total=("amount", "sum"))
    print("\nyear  projects  succeeded  pledged_total(원)")
    for y, r in g.iterrows():
        if pd.notna(y) and y >= 2018:
            print(f"{int(y)}   {int(r['projects']):7,}  {int(r['succeeded']):7,}  {int(r['pledged_total']):>16,}")


if __name__ == "__main__":
    main()
