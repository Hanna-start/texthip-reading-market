import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import pandas as pd

apiKey = get_secret("KOSIS_API_KEY")

# We query Table: DT_1KC2020. Industry categories: R90 (Creative, Arts, Recreation), J59 (Motion Picture, Video, TV, Music), T (Total)
# Let's request the last 70 months.
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&itmId=T1+&objL1=T+J5811+R90+J59+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"

try:
    print(f"Requesting KOSIS Culture/Arts: {url}")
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
            c1_nm = row.get('C1_NM', c1)
            dt_raw = row.get('PRD_DE', '')
            val_raw = row.get('DT', '0')
            if len(dt_raw) == 6:
                date_str = f"{dt_raw[:4]}-{dt_raw[4:]}-01"
            else:
                continue
            try:
                val_float = float(val_raw)
                records.append({
                    'date': date_str,
                    'code': c1,
                    'metric': c1_nm,
                    'value': val_float
                })
            except ValueError:
                continue
                
        df = pd.DataFrame(records)
        df_pivot = df.pivot(index='date', columns='code', values='value').sort_index()
        df_pivot.index = pd.to_datetime(df_pivot.index)
        
        print("\n=== December Values ===")
        decembers = df_pivot[df_pivot.index.month == 12]
        print(decembers)
        
        print("\n=== Late 2024 to Early 2025 Trend ===")
        print(df_pivot.loc['2024-09-01':'2025-03-01'])
        
        print("\n=== Full Data since 2024 ===")
        print(df_pivot[df_pivot.index >= '2024-01-01'].to_string())
        
except Exception as e:
    print("Error:", e)
