import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import sys

url = f"http://www.aladin.co.kr/ttb/api/ItemList.aspx?ttbkey={get_secret('ALADDIN_KEY')}&QueryType=Bestseller&MaxResults=5&start=1&SearchTarget=Book&output=js&Version=20131101"

print(f"Requesting URL: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    with urllib.request.urlopen(req) as response:
        status = response.status
        print(f"HTTP Status Code: {status}")
        data = response.read().decode('utf-8')
        
        # Strip trailing semicolon if output=js adds one
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
            
        parsed = json.loads(data)
        
        if 'errorMessage' in parsed:
            print(f"Aladdin API Error: {parsed['errorMessage']}")
            sys.exit(1)
            
        print("\n=== API Test Success! ===")
        print(f"Version: {parsed.get('version')}")
        print(f"Total Results: {parsed.get('totalResults')}")
        print("\nTop Bestsellers Preview:")
        for idx, item in enumerate(parsed.get('item', []), 1):
            print(f"{idx}. {item.get('title')} - {item.get('author')}")
            
except Exception as e:
    print(f"Execution Error: {e}")
    sys.exit(1)
