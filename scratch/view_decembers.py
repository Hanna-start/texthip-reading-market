import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import pandas as pd

apiKey = get_secret("KOSIS_API_KEY")
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&itmId=T1+&objL1=T+J5811+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"

try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        parsed = json.loads(fixed_data)
        
        records = []
        for row in parsed:
            c1 = row.get('C1')
            dt_raw = row.get('PRD_DE', '')
            val_raw = row.get('DT', '0')
            if len(dt_raw) == 6:
                date_str = f"{dt_raw[:4]}-{dt_raw[4:]}-01"
            else:
                continue
            try:
                val_float = float(val_raw)
                metric_name = "total_index" if c1 == 'T' else "book_index"
                records.append({
                    'date': date_str,
                    'metric': metric_name,
                    'value': val_float
                })
            except ValueError:
                continue
                
        df = pd.DataFrame(records)
        df_pivot = df.pivot(index='date', columns='metric', values='value').sort_index()
        df_pivot.index = pd.to_datetime(df_pivot.index)
        
        # Filter decembers
        decembers = df_pivot[df_pivot.index.month == 12]
        print("=== December Values ===")
        print(decembers)
        
        print("\n=== All Data since 2021 ===")
        print(df_pivot[df_pivot.index >= '2021-01-01'].to_string())
        
except Exception as e:
    print("Error:", e)
