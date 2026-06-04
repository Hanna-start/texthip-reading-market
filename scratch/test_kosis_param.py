import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import sys

apiKey = get_secret("KOSIS_API_KEY")

# Try calling statisticsParameterData.do with minimal month and objL1/L2=ALL
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&orgId=101&tblId=DT_1K31002&prdSe=M&newPrdMulti=202301:202301&format=json&jsonVD=Y&itmId=ALL&objL1=ALL&objL2=ALL"

print(f"Requesting KOSIS parameter data: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        print("Raw Response Output:")
        print(data[:1000])
        
        # Try to parse
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        try:
            parsed = json.loads(fixed_data)
            print("\nParsed JSON:")
            if isinstance(parsed, list):
                print(f"Length of response: {len(parsed)}")
                if len(parsed) > 0:
                    print("First item keys and values:")
                    for k, v in parsed[0].items():
                        print(f"- {k}: {v}")
            else:
                print(parsed)
        except Exception as e:
            print("Parse Error:", e)
except Exception as e:
    print(f"Connection Error: {e}")
sys.exit(0)
