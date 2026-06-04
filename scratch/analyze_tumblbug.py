"""Analyze the Tumblbug publication census: yearly + subcategory + state breakdown.
Separates ONGOING (unresolved) from succeeded/failed so recent success rates aren't
understated. Saves a tidy yearly CSV for the report.
"""
import sys
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

df = pd.read_csv("data/tumblbug_publication_raw.csv")
df["dt"] = pd.to_datetime(df["fundingStartDate"], errors="coerce")
df["year"] = df["dt"].dt.year
df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

# state buckets
def bucket(s):
    s = str(s)
    if s.startswith("ongoing"):
        return "ongoing"
    if s.startswith("succeeded"):
        return "succeeded"
    return "failed"  # failed, cancelled
df["bucket"] = df["state"].apply(bucket)

print("=== STATE DISTRIBUTION ===")
print(df["bucket"].value_counts().to_string())

print("\n=== YEARLY (2018-2026) ===")
print(f"{'year':5}{'launched':>9}{'resolved':>9}{'succeeded':>10}{'succ_rate':>10}"
      f"{'pledged(억)':>12}{'per_proj(만)':>12}")
rows = []
for y, g in df.groupby("year"):
    if pd.isna(y) or y < 2018:
        continue
    launched = len(g)
    resolved = (g["bucket"] != "ongoing").sum()
    succ = (g["bucket"] == "succeeded").sum()
    rate = succ / resolved * 100 if resolved else float("nan")
    pledged = g["amount"].sum()
    per = g["amount"].mean() / 1e4
    rows.append({"year": int(y), "launched": launched, "resolved": int(resolved),
                 "succeeded": int(succ), "succ_rate": round(rate, 1),
                 "pledged_won": int(pledged), "pledged_eok": round(pledged / 1e8, 1),
                 "per_project_man": round(per, 1)})
    note = " (부분, ~5개월)" if y == 2026 else ""
    print(f"{int(y):<5}{launched:>9,}{int(resolved):>9,}{int(succ):>10,}{rate:>9.1f}%"
          f"{pledged/1e8:>11.1f}{per:>11.0f}{note}")
pd.DataFrame(rows).to_csv("data/tumblbug_yearly.csv", index=False, encoding="utf-8-sig")

# YoY in project count
print("\n=== 프로젝트 수 YoY ===")
yc = {r["year"]: r["launched"] for r in rows}
for y in sorted(yc):
    if y - 1 in yc:
        yoy = (yc[y] / yc[y - 1] - 1) * 100
        print(f"  {y}: {yc[y]:,}  ({yoy:+.0f}% YoY)")

# subcategory shift: literary (소설/시/에세이/그림책/웹소설) vs the rest, 2022 vs 2023 vs 2024
print("\n=== 세부카테고리 TOP, 연도별 프로젝트 수 (2021-2025) ===")
piv = (df[df["year"].between(2021, 2025)]
       .pivot_table(index="categoryName", columns="year", values="id",
                    aggfunc="count", fill_value=0))
piv["합계"] = piv.sum(axis=1)
piv = piv.sort_values("합계", ascending=False)
print(piv.head(14).to_string())


if __name__ == "__main__":
    pass
