import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import sys

# Test month-only query with Week
# Try start=1 & MaxResults=50 to fetch top 50
url = f"http://www.aladin.co.kr/ttb/api/ItemList.aspx?ttbkey={get_secret('ALADDIN_KEY')}&QueryType=Bestseller&SearchTarget=Book&Year=2023&Month=5&Week=1&MaxResults=5&start=1&output=js&Version=20131101"

print(f"Requesting historical bestseller: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
        parsed = json.loads(data)
        
        if 'errorMessage' in parsed:
            print(f"Error from Aladdin: {parsed['errorMessage']}")
            sys.exit(1)
            
        print("Success! Month-only query works.")
        print(f"Bestseller list for 2023-05 has {parsed.get('totalResults')} total items.")
        print("\nFirst Item Fields:")
        items = parsed.get('item', [])
        if items:
            first_item = items[0]
            for key, val in first_item.items():
                # print key and type
                print(f"- {key}: {val if not isinstance(val, (dict, list)) else type(val)}")
        else:
            print("No items found.")
            
except Exception as e:
    print(f"Connection Error: {e}")
    sys.exit(1)
