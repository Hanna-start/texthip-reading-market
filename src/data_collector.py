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

# API credentials are loaded from environment / .secrets.env (see credentials.py)
ALADDIN_KEY = get_secret("ALADDIN_KEY")
NAVER_CLIENT_ID = get_secret("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET = get_secret("NAVER_CLIENT_SECRET")

# Setup directories
DATA_DIR = "data"
RAW_DIR = os.path.join(DATA_DIR, "raw")
os.makedirs(RAW_DIR, exist_ok=True)


# =====================================================================
# Helper: Call Aladdin API with retry logic
# =====================================================================
def query_aladdin(query_type, year, month, week, start=1, max_results=50):
    url = (
        f"http://www.aladin.co.kr/ttb/api/ItemList.aspx?"
        f"ttbkey={ALADDIN_KEY}&QueryType={query_type}&SearchTarget=Book"
        f"&Year={year}&Month={month}&Week={week}&MaxResults={max_results}"
        f"&start={start}&output=js&Version=20131101"
    )
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    req = urllib.request.Request(url, headers=headers)
    
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                data = response.read().decode('utf-8')
                if data.strip().endswith(';'):
                    data = data.strip()[:-1]
                parsed = json.loads(data)
                
                if 'errorMessage' in parsed:
                    err = parsed['errorMessage']
                    # '날짜가 올바르지 않습니다' error indicates the week doesn't exist
                    if "날짜" in err or "date" in err.lower():
                        return None, "INVALID_WEEK"
                    return None, err
                return parsed, None
        except Exception as e:
            print(f"Aladdin API warning (attempt {attempt+1}/3): {e}")
            time.sleep(1)
            
    return None, "CONNECTION_ERROR"


# =====================================================================
# 1. L2: Aladdin Bestseller Top 100 Collection
# =====================================================================
def collect_l2_aladdin(months_limit=36):
    print("\n--- Starting L2 Aladdin Bestseller Collection (Past 36 Months) ---")
    
    # Generate list of years and months to fetch
    current_date = datetime.now()
    fetch_targets = []
    
    # Start from previous month to ensure complete historical data
    target_date = current_date.replace(day=1) - timedelta(days=1)
    
    for _ in range(months_limit):
        fetch_targets.append((target_date.year, target_date.month))
        # Move back one month
        target_date = target_date.replace(day=1) - timedelta(days=1)
        
    fetch_targets.reverse() # Chronological order
    
    all_bestsellers = []
    
    for year, month in fetch_targets:
        print(f"Fetching bestsellers for {year}-{month:02d}...")
        
        # Aladdin has 1 to 5 weeks per month. We loop until API returns INVALID_WEEK.
        for week in range(1, 6):
            # Page 1 (Rank 1-50)
            p1, err = query_aladdin("Bestseller", year, month, week, start=1, max_results=50)
            if err == "INVALID_WEEK":
                # Week doesn't exist, stop week loop for this month
                break
            if err or not p1:
                print(f"  Week {week} failed: {err}")
                continue
                
            # Page 2 (Rank 51-100)
            p2, err2 = query_aladdin("Bestseller", year, month, week, start=2, max_results=50)
            
            items = p1.get('item', [])
            if p2 and 'item' in p2:
                items.extend(p2['item'])
                
            print(f"  Week {week}: Successfully retrieved {len(items)} items.")
            
            # Record parsing
            for idx, item in enumerate(items, 1):
                cat_name = item.get('categoryName', '')
                # Parse second level category
                # e.g., "국내도서>소설/시/희곡>한국소설" -> "소설/시/희곡"
                cat_parts = cat_name.split('>')
                main_category = cat_parts[1] if len(cat_parts) > 1 else (cat_parts[0] if cat_parts else "기타")
                
                all_bestsellers.append({
                    'year': year,
                    'month': month,
                    'week': week,
                    'rank': idx,
                    'title': item.get('title'),
                    'author': item.get('author'),
                    'category_name_raw': cat_name,
                    'main_category': main_category,
                    'pub_date': item.get('pubDate'),
                    'isbn13': item.get('isbn13'),
                    'itemId': item.get('itemId'),
                    'sales_point': int(item.get('salesPoint', 0))
                })
            
            # Polite delay to prevent rate limiting
            time.sleep(0.5)
            
    df = pd.DataFrame(all_bestsellers)
    raw_path = os.path.join(RAW_DIR, "l2_aladdin_weekly_raw.csv")
    df.to_csv(raw_path, index=False, encoding='utf-8-sig')
    print(f"Saved weekly raw bestseller data to {raw_path}")
    
    # Calculate Monthly List Presence (Category Composition Ratio)
    # Group by Year, Month, and calculate the proportion of each main_category in Top 100 entries.
    df['date'] = df.apply(lambda r: f"{r['year']}-{r['month']:02d}-01", axis=1)
    
    # Calculate occurrences per month
    monthly_counts = df.groupby(['date', 'main_category']).size().reset_index(name='count')
    # Calculate total occurrences per month to determine share
    monthly_totals = df.groupby('date').size().reset_index(name='total')
    
    monthly_presence = pd.merge(monthly_counts, monthly_totals, on='date')
    monthly_presence['value'] = (monthly_presence['count'] / monthly_presence['total']) * 100.0
    monthly_presence['layer'] = 'L2'
    monthly_presence['source'] = 'Aladdin'
    monthly_presence['metric'] = monthly_presence['main_category']
    
    l2_presence = monthly_presence[['date', 'layer', 'metric', 'value', 'source']]
    presence_path = os.path.join(DATA_DIR, "l2_list_presence.csv")
    l2_presence.to_csv(presence_path, index=False, encoding='utf-8-sig')
    print(f"Saved L2 Monthly List Presence to {presence_path}")
    return l2_presence


# =====================================================================
# 2. L3: Naver DataLab API Collection
# =====================================================================
def query_naver_datalab(body):
    url = "https://openapi.naver.com/v1/datalab/search"
    req_body = json.dumps(body).encode("utf-8")
    
    req = urllib.request.Request(url, data=req_body)
    req.add_header("X-Naver-Client-Id", NAVER_CLIENT_ID)
    req.add_header("X-Naver-Client-Secret", NAVER_CLIENT_SECRET)
    req.add_header("Content-Type", "application/json")
    
    try:
        with urllib.request.urlopen(req) as response:
            res_code = response.getcode()
            if res_code == 200:
                data = response.read().decode('utf-8')
                return json.loads(data)
    except Exception as e:
        print(f"Naver DataLab API Error: {e}")
        
    return None


def collect_l3_naver():
    print("\n--- Starting L3 Naver DataLab Search Trend Collection ---")
    
    # Define our keyword groups based on frozen specifications
    # ①일반('독서','책') ②포맷('전자책','웹소설','오디오북','독서모임') ③현상('텍스트힙','북스타그램')
    keyword_groups = [
        {"groupName": "general", "keywords": ["독서", "책읽기", "독서습관"]},
        {"groupName": "format_ebook", "keywords": ["전자책", "밀리의서재", "리디북스", "ebook"]},
        {"groupName": "format_webnovel", "keywords": ["웹소설", "카카오페이지", "네이버시리즈"]},
        {"groupName": "format_audiobook", "keywords": ["오디오북", "윌라"]},
        {"groupName": "format_club", "keywords": ["독서모임", "트레바리"]},
        {"groupName": "phenomenon_texthip", "keywords": ["텍스트힙", "texthip", "독서인증"]},
        {"groupName": "phenomenon_bookstagram", "keywords": ["북스타그램", "책스타그램"]}
    ]
    
    # Target date: 2021-01-01 to Present (Weekly grain)
    start_date = "2021-01-01"
    end_date = datetime.now().strftime("%Y-%m-%d")
    
    # We call Naver API in blocks because it allows max 5 keyword groups in one request.
    # Group block A: General + Ebook + Webnovel + Audiobook + Club
    # Group block B: Texthip + Bookstagram + General (for normalization anchor)
    
    block_a_groups = keyword_groups[:5]
    block_b_groups = [keyword_groups[0]] + keyword_groups[5:] # Use general as baseline anchor
    
    body_a = {
        "startDate": start_date,
        "endDate": end_date,
        "timeUnit": "week",
        "keywordGroups": block_a_groups
    }
    
    body_b = {
        "startDate": start_date,
        "endDate": end_date,
        "timeUnit": "week",
        "keywordGroups": block_b_groups
    }
    
    res_a = query_naver_datalab(body_a)
    time.sleep(0.5)
    res_b = query_naver_datalab(body_b)
    
    if not res_a or not res_b:
        print("Failed to fetch Naver DataLab Search Trends.")
        return None
        
    # Process and align ratios.
    # Because Naver Search Trend indexes the maximum value in the request as 100, 
    # we need to normalize block B relative to block A using the "general" baseline.
    
    df_list = []
    
    # Parse Block A
    for res_group in res_a.get('results', []):
        group_name = res_group.get('title')
        for data_point in res_group.get('data', []):
            df_list.append({
                'date': data_point.get('period'),
                'metric': f"naver_search_{group_name}",
                'value': float(data_point.get('ratio')),
                'layer': 'L3',
                'source': 'Naver'
            })
            
    # Parse Block B (Normalized relative to 'general')
    # 1. Find general ratio factor over time
    general_a = {dp['period']: float(dp['ratio']) for dp in res_a['results'][0]['data']}
    general_b = {dp['period']: float(dp['ratio']) for dp in res_b['results'][0]['data']}
    
    for res_group in res_b.get('results', [])[1:]: # Skip 'general' baseline in block B
        group_name = res_group.get('title')
        for data_point in res_group.get('data', []):
            period = data_point.get('period')
            ratio_b = float(data_point.get('ratio'))
            
            # Normalize: Value = ratio_b * (General_A_ratio / General_B_ratio)
            gen_a = general_a.get(period, 0)
            gen_b = general_b.get(period, 1.0)
            factor = gen_a / gen_b if gen_b > 0 else 0
            normalized_value = ratio_b * factor
            
            df_list.append({
                'date': period,
                'metric': f"naver_search_{group_name}",
                'value': normalized_value,
                'layer': 'L3',
                'source': 'Naver'
            })
            
    df = pd.DataFrame(df_list)
    naver_path = os.path.join(DATA_DIR, "l3_naver_trends.csv")
    df.to_csv(naver_path, index=False, encoding='utf-8-sig')
    print(f"Saved L3 Naver Search Trends to {naver_path}")
    
    # --- Collect demographic age/gender breakdown ---
    # To keep code simple yet powerful, we fetch demographics for 'general' and 'phenomenon_texthip'
    print("Collecting demographic breakdowns for key metrics...")
    demo_list = []
    
    # 1. Gender breakdown (Female vs Male)
    body_gender_f = {
        "startDate": start_date,
        "endDate": end_date,
        "timeUnit": "month",
        "keywordGroups": [{"groupName": "texthip", "keywords": ["텍스트힙"]}],
        "gender": "f"
    }
    body_gender_m = {
        "startDate": start_date,
        "endDate": end_date,
        "timeUnit": "month",
        "keywordGroups": [{"groupName": "texthip", "keywords": ["텍스트힙"]}],
        "gender": "m"
    }
    
    res_f = query_naver_datalab(body_gender_f)
    time.sleep(0.5)
    res_m = query_naver_datalab(body_gender_m)
    
    if res_f and res_m:
        data_f = {dp['period']: float(dp['ratio']) for dp in res_f['results'][0]['data']}
        data_m = {dp['period']: float(dp['ratio']) for dp in res_m['results'][0]['data']}
        
        for period in sorted(list(set(data_f.keys()) | set(data_m.keys()))):
            val_f = data_f.get(period, 0)
            val_m = data_m.get(period, 0)
            total = val_f + val_m
            
            share_f = (val_f / total * 100) if total > 0 else 50
            share_m = (val_m / total * 100) if total > 0 else 50
            
            # Format as first of month date
            date_str = f"{period}-01"
            
            demo_list.append({'date': date_str, 'layer': 'L3', 'metric': 'texthip_gender_female_share', 'value': share_f, 'source': 'NaverDemographics'})
            demo_list.append({'date': date_str, 'layer': 'L3', 'metric': 'texthip_gender_male_share', 'value': share_m, 'source': 'NaverDemographics'})
            
    df_demo = pd.DataFrame(demo_list)
    if not df_demo.empty:
        demo_path = os.path.join(DATA_DIR, "l3_naver_demographics.csv")
        df_demo.to_csv(demo_path, index=False, encoding='utf-8-sig')
        print(f"Saved L3 demographic trends to {demo_path}")
        
    return df


# =====================================================================
# 3. L3: Google Trends Integration (Pytrends)
# =====================================================================
def collect_l3_google():
    print("\n--- Starting L3 Google Trends Integration (Global Index) ---")
    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl='ko', tz=9)
        
        # Global query for Texthip and reading
        kw_list = ["텍스트힙", "독서"]
        print(f"Querying Google Trends for: {kw_list}")
        pytrends.build_payload(kw_list, cat=0, timeframe='2021-01-01 2026-06-01', geo='', gprop='')
        
        df_interest = pytrends.interest_over_time()
        if not df_interest.empty:
            google_list = []
            for col in kw_list:
                for idx, row in df_interest.iterrows():
                    google_list.append({
                        'date': idx.strftime("%Y-%m-%d"),
                        'metric': f"google_search_{col}",
                        'value': float(row[col]),
                        'layer': 'L3',
                        'source': 'GoogleTrends'
                    })
            df_g = pd.DataFrame(google_list)
            g_path = os.path.join(DATA_DIR, "l3_google_trends.csv")
            df_g.to_csv(g_path, index=False, encoding='utf-8-sig')
            print(f"Saved Google Trends to {g_path}")
            return df_g
    except Exception as e:
        print(f"Google Trends Warning (Rate limit or network block): {e}")
        print("Continuing with Naver DataLab search index as main L3 source.")
        
    return None


# =====================================================================
# 4. L1: Market Skeleton Parser (Loads user CSV file)
# =====================================================================
def process_l1_kosis():
    print("\n--- Processing L1 KOSIS Data via API ---")
    apiKey = get_secret("KOSIS_API_KEY")
    # Query using the verified table code and categories (J5811 for Book Publishing)
    url = (
        f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList"
        f"&apiKey={apiKey}&itmId=T1+T2+T3+&objL1=G4761+J581+J5811+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8="
        f"&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"
    )
    
    parsed_records = []
    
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
                # C1 == J5811 is 'Book publishing', ITM_ID == T1 is 'Value' (Index Value)
                if row.get('C1') == 'J5811' and row.get('ITM_ID') == 'T1':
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
                            'metric': 'book_production_index',
                            'value': val_float,
                            'source': 'KOSIS'
                        })
                    except ValueError:
                        continue
                        
            if parsed_records:
                df_parsed = pd.DataFrame(parsed_records)
                df_parsed = df_parsed.sort_values(by='date').reset_index(drop=True)
                parsed_path = os.path.join(DATA_DIR, "l1_market_skeleton.csv")
                df_parsed.to_csv(parsed_path, index=False, encoding='utf-8-sig')
                print(f"SUCCESS: Saved {len(df_parsed)} KOSIS API records to {parsed_path}")
                return df_parsed
            else:
                print("No matching Book Publishing (J5811) Value Index (T1) records found in KOSIS response.")
                raise ValueError("No matching records")
                
    except Exception as e:
        print(f"KOSIS API failed ({e}). Falling back to offline CSV or Mock data.")
        kosis_file = os.path.join(DATA_DIR, "kosis_production_index.csv")
        
        if os.path.exists(kosis_file):
            print(f"Loading fallback local CSV from {kosis_file}...")
            try:
                df_kosis = pd.read_csv(kosis_file, encoding='cp949')
                parsed_local = []
                date_col = None
                val_col = None
                for col in df_kosis.columns:
                    col_clean = str(col).strip()
                    if '시점' in col_clean or 'Date' in col_clean:
                        date_col = col
                    if '서적' in col_clean or '지수' in col_clean or 'Value' in col_clean or '데이터' in col_clean:
                        val_col = col
                if date_col and val_col:
                    for _, row in df_kosis.iterrows():
                        dt_raw = str(row[date_col]).strip()
                        val_raw = str(row[val_col]).strip()
                        dt_clean = re.sub(r'[^0-9]', '', dt_raw)
                        if len(dt_clean) == 6:
                            date_str = f"{dt_clean[:4]}-{dt_clean[4:]}-01"
                        else:
                            continue
                        try:
                            val_float = float(val_raw)
                            parsed_local.append({
                                'date': date_str,
                                'layer': 'L1',
                                'metric': 'book_production_index',
                                'value': val_float,
                                'source': 'KOSIS_CSV'
                            })
                        except ValueError:
                            continue
                if parsed_local:
                    df_parsed = pd.DataFrame(parsed_local)
                    df_parsed = df_parsed.sort_values(by='date').reset_index(drop=True)
                    parsed_path = os.path.join(DATA_DIR, "l1_market_skeleton.csv")
                    df_parsed.to_csv(parsed_path, index=False, encoding='utf-8-sig')
                    print(f"SUCCESS: Saved {len(df_parsed)} KOSIS CSV records to {parsed_path}")
                    return df_parsed
            except Exception as le:
                print(f"Local CSV parsing failed: {le}")

        print("Generating mock skeleton baseline data as final fallback...")
        dates = pd.date_range(start="2021-01-01", end=datetime.now(), freq='MS')
        mock_list = []
        for d in dates:
            mock_list.append({
                'date': d.strftime("%Y-%m-%d"),
                'layer': 'L1',
                'metric': 'book_production_index_mock',
                'value': 100.0 + (d.month % 3) * 2.5 - (d.year - 2021) * 1.8,
                'source': 'KOSIS_Mock'
            })
        df_mock = pd.DataFrame(mock_list)
        return df_mock


# =====================================================================
# 5. Pipeline Consolidation
# =====================================================================
def consolidate_all():
    print("\n--- Consolidating All Layers into Unified Long-Form Schema ---")
    dfs = []
    
    # 1. L1
    l1_df = process_l1_kosis()
    if l1_df is not None:
        dfs.append(l1_df)
        
    # 2. L2
    l2_df = None
    l2_path = os.path.join(DATA_DIR, "l2_list_presence.csv")
    if os.path.exists(l2_path):
        l2_df = pd.read_csv(l2_path)
        dfs.append(l2_df)
    else:
        print("L2 file not found, skipping L2 consolidation.")
        
    # 3. L3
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
        # Ensure column layout
        unified_df = unified_df[['date', 'layer', 'metric', 'value', 'source']]
        # Sort chronologically
        unified_df = unified_df.sort_values(by=['date', 'layer', 'metric']).reset_index(drop=True)
        
        unified_path = os.path.join(DATA_DIR, "unified_longform.csv")
        unified_df.to_csv(unified_path, index=False, encoding='utf-8-sig')
        print(f"\nSUCCESS: Created unified long-form dataset with {len(unified_df)} rows at: {unified_path}")
        print("Schema: date / layer / metric / value / source")
        return unified_df
    else:
        print("No datasets collected to consolidate.")
        return None


# =====================================================================
# Main Execution Entry
# =====================================================================
if __name__ == "__main__":
    # Collect layers
    collect_l2_aladdin(months_limit=36)
    collect_l3_naver()
    collect_l3_google()
    
    # Merge and build unified output
    consolidate_all()
