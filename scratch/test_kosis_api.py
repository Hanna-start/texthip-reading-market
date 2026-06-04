import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import sys

# Try the standard example key from KOSIS guide
# tblId DT_1K31002 is '산업별 서비스업생산지수(2020=100.0)'
# orgId 101 (Statistics Korea)
# Get statistical items list to explore column codes
url = f"https://kosis.kr/openapi/statisticsItemList.do?method=getList&apiKey={get_secret('KOSIS_API_KEY')}&format=json&vwCd=MT_ZTITLE&tblId=DT_1K31002"

print(f"Requesting KOSIS Item List: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        print(f"Response preview: {data[:1000]}")
except Exception as e:
    print(f"Connection Error: {e}")
sys.exit(0)
