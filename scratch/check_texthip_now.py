"""Quick check: is '텍스트힙' still being searched in 2026? (one-off, prints to stdout)"""
import os, sys, json, urllib.request
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402

client_id = get_secret("NAVER_CLIENT_ID")
client_secret = get_secret("NAVER_CLIENT_SECRET")
url = "https://openapi.naver.com/v1/datalab/search"


def fetch(time_unit, start, end):
    body = {
        "startDate": start,
        "endDate": end,
        "timeUnit": time_unit,
        "keywordGroups": [
            {"groupName": "텍스트힙", "keywords": ["텍스트힙", "text hip", "텍스트 힙"]}
        ],
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    req.add_header("X-Naver-Client-Id", client_id)
    req.add_header("X-Naver-Client-Secret", client_secret)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as r:
        parsed = json.loads(r.read().decode("utf-8"))
    return parsed["results"][0]["data"]


print("=== MONTHLY '텍스트힙' 검색 관심도 (2024-01 ~ 2026-06, max=100 정규화) ===")
monthly = fetch("month", "2024-01-01", "2026-06-04")
peak = max(d["ratio"] for d in monthly)
for d in monthly:
    bar = "#" * int(d["ratio"] / 2)
    print(f"{d['period']}  {d['ratio']:6.2f}  {bar}")
print(f"\nPEAK = {peak:.2f}")
last6 = monthly[-6:]
print("최근 6개월 평균 =", round(sum(x['ratio'] for x in last6)/len(last6), 2))
print("피크 대비 최근값 비율 =", round(monthly[-1]['ratio']/peak*100, 1), "%")

print("\n=== WEEKLY 최근 (2025-09 ~ 2026-06) ===")
weekly = fetch("week", "2025-09-01", "2026-06-04")
for d in weekly:
    print(f"{d['period']}  {d['ratio']:6.2f}")
