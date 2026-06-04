import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import os
import time
import urllib.request
import urllib.parse
import json
import re
from datetime import datetime, timedelta
import pandas as pd

# Load API credentials
ALADDIN_KEY = get_secret("ALADDIN_KEY")
NAVER_CLIENT_ID = get_secret("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET = get_secret("NAVER_CLIENT_SECRET")

# Setup directories
DATA_DIR = "data"
RAW_DIR = os.path.join(DATA_DIR, "raw")
os.makedirs(RAW_DIR, exist_ok=True)


# =====================================================================
# 1. L1: Extended Market Skeleton Parser (All 3 Codes)
# =====================================================================
def process_l1_kosis_extended():
    print("\n--- Processing Extended L1 KOSIS Data (G4761, J581, J5811) ---")
    apiKey = get_secret("KOSIS_API_KEY")
    # Query using verified table code and categories
    url = (
        f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList"
        f"&apiKey={apiKey}&itmId=T1+T2+T3+&objL1=G4761+J581+J5811+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8="
        f"&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"
    )
    
    parsed_records = []
    category_map = {
        'G4761': 'kosis_retail_books_stationery',  # 서적 및 문구용품 소매업
        'J581': 'kosis_publishing_all',            # 서적 잡지 및 기타 출판업
        'J5811': 'kosis_publishing_books'          # 서적 출판업
    }
    
    try:
        print(f"Requesting KOSIS API: {url}")
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            data = response.read().decode('utf-8')
            
            if data.strip().endswith(';'):
                data = data.strip()[:-1]
                
            fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
            parsed = json.loads(fixed_data)
            
            if isinstance(parsed, dict) and 'err' in parsed:
                print(f"KOSIS API Error code: {parsed.get('err')}, msg: {parsed.get('errMsg')}")
                raise ValueError("KOSIS API Error response")
                
            for row in parsed:
                c1_code = row.get('C1')
                # Process only if C1 is one of our target codes and ITM_ID == T1 (Value Index)
                if c1_code in category_map and row.get('ITM_ID') == 'T1':
                    dt_raw = row.get('PRD_DE', '')
                    val_raw = row.get('DT', '0')
                    
                    if len(dt_raw) == 6:
                        date_str = f"{dt_raw[:4]}-{dt_raw[4:]}-01"
                    else:
                        continue
                        
                    try:
                        val_float = float(val_raw)
                        parsed_records.append({
                            'date': date_str,
                            'layer': 'L1',
                            'metric': category_map[c1_code],
                            'value': val_float,
                            'source': 'KOSIS'
                        })
                    except ValueError:
                        continue
                        
            if parsed_records:
                df_parsed = pd.DataFrame(parsed_records)
                df_parsed = df_parsed.sort_values(by=['date', 'metric']).reset_index(drop=True)
                parsed_path = os.path.join(DATA_DIR, "l1_market_skeleton_extended.csv")
                df_parsed.to_csv(parsed_path, index=False, encoding='utf-8-sig')
                print(f"SUCCESS: Saved {len(df_parsed)} extended KOSIS records to {parsed_path}")
                return df_parsed
            else:
                print("No matching KOSIS records found in API response.")
                raise ValueError("No matching records")
                
    except Exception as e:
        print(f"KOSIS API failed ({e}). Falling back to Mock data.")
        # Fallback to mock data for all 3 categories to prevent crashing
        dates = pd.date_range(start="2021-01-01", end=datetime.now(), freq='MS')
        mock_list = []
        for d in dates:
            date_str = d.strftime("%Y-%m-%d")
            base_val = 100.0 - (d.year - 2021) * 2.0
            mock_list.append({'date': date_str, 'layer': 'L1', 'metric': 'kosis_retail_books_stationery', 'value': base_val + 5.0, 'source': 'KOSIS_Mock'})
            mock_list.append({'date': date_str, 'layer': 'L1', 'metric': 'kosis_publishing_all', 'value': base_val - 2.0, 'source': 'KOSIS_Mock'})
            mock_list.append({'date': date_str, 'layer': 'L1', 'metric': 'kosis_publishing_books', 'value': base_val, 'source': 'KOSIS_Mock'})
        df_mock = pd.DataFrame(mock_list)
        return df_mock


# =====================================================================
# 2. Consolidation into Extended Long-Form
# =====================================================================
def consolidate_extended():
    print("\n--- Consolidating Extended Dataset ---")
    dfs = []
    
    # 1. L1 Extended
    l1_df = process_l1_kosis_extended()
    if l1_df is not None:
        dfs.append(l1_df)
        
    # 2. L2 (Load existing Aladdin cached presence to avoid hitting API limit/delay)
    l2_path = os.path.join(DATA_DIR, "l2_list_presence.csv")
    if os.path.exists(l2_path):
        dfs.append(pd.read_csv(l2_path))
    else:
        print("L2 cached file not found. Please run main data collector first.")
        
    # 3. L3 (Load existing Naver and Google cached trends)
    l3_naver_path = os.path.join(DATA_DIR, "l3_naver_trends.csv")
    l3_naver_demo = os.path.join(DATA_DIR, "l3_naver_demographics.csv")
    l3_google_path = os.path.join(DATA_DIR, "l3_google_trends.csv")
    
    if os.path.exists(l3_naver_path):
        dfs.append(pd.read_csv(l3_naver_path))
    if os.path.exists(l3_naver_demo):
        dfs.append(pd.read_csv(l3_naver_demo))
    if os.path.exists(l3_google_path):
        dfs.append(pd.read_csv(l3_google_path))
        
    if dfs:
        unified_df = pd.concat(dfs, ignore_index=True)
        unified_df = unified_df[['date', 'layer', 'metric', 'value', 'source']]
        unified_df = unified_df.sort_values(by=['date', 'layer', 'metric']).reset_index(drop=True)
        
        unified_path = os.path.join(DATA_DIR, "unified_longform_extended.csv")
        unified_df.to_csv(unified_path, index=False, encoding='utf-8-sig')
        print(f"SUCCESS: Created EXTENDED unified long-form dataset with {len(unified_df)} rows at: {unified_path}")
        return unified_df
    return None


if __name__ == "__main__":
    consolidate_extended()
