import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import sys

search_word = urllib.parse.quote("서비스업생산지수")
url = f"https://kosis.kr/openapi/statisticsMeta.do?method=getMeta&apiKey={get_secret('KOSIS_API_KEY')}&orgId=101&tblId=DT_1IN0001&format=json"

print(f"Searching KOSIS: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        print("Raw Response Output:")
        print(data[:2000])
        
        # Try to parse invalid json (keys without quotes)
        # e.g., {err:"30", errMsg:"..."} -> {"err":"30", "errMsg":"..."}
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        try:
            parsed = json.loads(fixed_data)
            print("\nSuccessfully parsed JSON after fixing:")
            if isinstance(parsed, dict) and 'err' in parsed:
                print("Error Details:", parsed)
            else:
                print(f"Results Count: {len(parsed)}")
                for idx, item in enumerate(parsed[:10], 1):
                    print(f"{idx}. {item.get('statJisuNm')} | TblId: {item.get('tblId')} | OrgId: {item.get('orgId')}")
        except Exception as e:
            print("Failed to parse fixed JSON:", e)
except Exception as e:
    print(f"Connection Error: {e}")
sys.exit(0)
