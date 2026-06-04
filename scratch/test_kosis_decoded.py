import urllib.request
import re
import json
import sys

# Test with base64-decoded 32-character hex key: 5d1f9f2b8428ef0859542f99ead65135
apiKey = "5d1f9f2b8428ef0859542f99ead65135"

url = f"https://kosis.kr/openapi/statisticsMeta.do?method=getMeta&apiKey={apiKey}&orgId=101&tblId=DT_1K31002&format=json"

print(f"Testing KOSIS with decoded hex key: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        print("Raw Response Output:")
        print(data[:1000])
        
        # Try parsing
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        try:
            parsed = json.loads(fixed_data)
            print("\nParsed JSON:")
            print(parsed)
        except Exception as e:
            print("Parse error:", e)
            
except Exception as e:
    print(f"Connection Error: {e}")
sys.exit(0)
