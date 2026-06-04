import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import sys

apiKey = get_secret("KOSIS_API_KEY")
# Fetch one month of data for ALL industries to inspect code mappings
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&itmId=T1+&objL1=ALL&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=1&orgId=101&tblId=DT_1KC2020"

print(f"Requesting KOSIS Industry Codes: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
            
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        parsed = json.loads(fixed_data)
        
        if isinstance(parsed, dict) and 'err' in parsed:
            print("KOSIS API Error:", parsed)
            sys.exit(1)
            
        print(f"\nSUCCESS: Retrieved {len(parsed)} industry rows.")
        unique_categories = {}
        for row in parsed:
            c1 = row.get("C1")
            c1_nm = row.get("C1_NM")
            c1_nm_eng = row.get("C1_NM_ENG")
            unique_categories[c1] = (c1_nm, c1_nm_eng)
            
        print("\nAll Available Industry Categories (objL1):")
        for k, v in sorted(unique_categories.items()):
            print(f"- {k}: {v[0]} ({v[1]})")
            
except Exception as e:
    print(f"Connection Error: {e}")
    sys.exit(1)
sys.exit(0)
