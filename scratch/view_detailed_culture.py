import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import pandas as pd

apiKey = get_secret("KOSIS_API_KEY")

# Let's search for subsectors of J59 and R90 to see which codes are available.
# We will query objL1=ALL for the latest month and filter codes starting with J59 or R90.
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&itmId=T1+&objL1=ALL&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=1&orgId=101&tblId=DT_1KC2020"

try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        parsed = json.loads(fixed_data)
        
        culture_codes = []
        for row in parsed:
            c1 = row.get('C1')
            c1_nm = row.get('C1_NM')
            if c1.startswith('J59') or c1.startswith('R90') or c1.startswith('R91'):
                culture_codes.append((c1, c1_nm))
                
        print("=== Available Detailed Culture/Arts/Recreation Codes ===")
        for code, name in sorted(culture_codes):
            print(f"- {code}: {name}")
            
except Exception as e:
    print("Error:", e)
