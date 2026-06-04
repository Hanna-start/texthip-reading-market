import urllib.request
import json
import sys

# Search ECOS StatisticTableList for service production index
# Using key 'sample'
url = "https://ecos.bok.or.kr/api/StatisticTableList/sample/json/kr/1/1000/"

print(f"Requesting EOK ECOS: {url}")
try:
    req = urllib.request.Request(
        url, 
        headers={'User-Agent': 'Mozilla/5.0'}
    )
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        parsed = json.loads(data)
        
        # Check if error or success
        if "StatisticTableList" in parsed:
            rows = parsed["StatisticTableList"]["row"]
            print(f"Successfully retrieved {len(rows)} tables.")
            
            # Filter for service industry index
            matching = []
            for row in rows:
                title = row.get("STAT_NAME", "")
                if "서비스업" in title or "생산지수" in title:
                    matching.append(row)
            
            print("\nMatching ECOS Tables:")
            for m in matching[:20]:
                print(f"Code: {m.get('STAT_CODE')} | Name: {m.get('STAT_NAME')}")
        else:
            print("Response error:", parsed)
except Exception as e:
    print(f"Connection Error: {e}")
