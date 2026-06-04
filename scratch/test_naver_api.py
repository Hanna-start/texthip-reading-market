import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import sys

# Test Naver DataLab API using Client ID only (with empty/dummy secret to trigger check)
client_id = get_secret("NAVER_CLIENT_ID")
client_secret = get_secret("NAVER_CLIENT_SECRET")  # Client Secret is required by Naver API

url = "https://openapi.naver.com/v1/datalab/search"
body = {
    "startDate": "2021-01-01",
    "endDate": "2021-02-01",
    "timeUnit": "month",
    "keywordGroups": [
        {
            "groupName": "독서",
            "keywords": ["독서", "책"]
        }
    ]
}

data = json.dumps(body).encode("utf-8")
print(f"Testing Naver API with Client ID: {client_id}")

try:
    req = urllib.request.Request(url, data=data)
    req.add_header("X-Naver-Client-Id", client_id)
    req.add_header("X-Naver-Client-Secret", client_secret)
    req.add_header("Content-Type", "application/json")
    
    with urllib.request.urlopen(req) as response:
        print("Status Code:", response.getcode())
        print(response.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    try:
        err_msg = e.read().decode("utf-8")
        print("Error details from Naver:", err_msg)
    except:
        pass
except Exception as e:
    print(f"Connection Error: {e}")
