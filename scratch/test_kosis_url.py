import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import re
import sys

# Query with the parameters discovered from the user's generated URL
# We replace newEstPrdCnt=3 with newPrdMulti=202101:202606 to fetch the entire 5-year timeline
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={get_secret('KOSIS_API_KEY')}&itmId=T1+T2+T3+&objL1=G4761+J581+J5811+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"

print(f"Requesting user-validated KOSIS URL: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        
        # Strip trailing semicolon if KOSIS adds it
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
            
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        parsed = json.loads(fixed_data)
        
        if isinstance(parsed, dict) and 'err' in parsed:
            print("KOSIS API Error:", parsed)
            sys.exit(1)
            
        print(f"\n=== KOSIS SUCCESS! ===")
        print(f"Fetched {len(parsed)} data rows.")
        if len(parsed) > 0:
            unique_items = {}
            unique_cats = {}
            for row in parsed:
                itm_id = row.get("ITM_ID")
                itm_nm = row.get("ITM_NM_ENG")
                c1_id = row.get("C1")
                c1_nm = row.get("C1_NM_ENG")
                unique_items[itm_id] = itm_nm
                unique_cats[c1_id] = c1_nm
                
            print("\nUnique ITM_ID mapping:")
            for k, v in unique_items.items():
                print(f"- {k}: {v}")
                
            print("\nUnique C1 (Category) mapping:")
            for k, v in unique_cats.items():
                print(f"- {k}: {v}")
except Exception as e:
    print(f"Connection Error: {e}")
    sys.exit(1)
sys.exit(0)
