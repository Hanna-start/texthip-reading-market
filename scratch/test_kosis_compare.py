import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import re
import json
import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Set Korean font for Windows
plt.rc('font', family='Malgun Gothic')
plt.rc('axes', unicode_minus=False)

apiKey = get_secret("KOSIS_API_KEY")
DATA_DIR = r"D:\book-market-analysis\data"
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# Fetch both J5811 (Books) and T (Total Index) for last 70 months
url = f"https://kosis.kr/openapi/Param/statisticsParameterData.do?method=getList&apiKey={apiKey}&itmId=T1+&objL1=T+J5811+&objL2=&objL3=&objL4=&objL5=&objL6=&objL7=&objL8=&format=json&jsonVD=Y&prdSe=M&newEstPrdCnt=70&orgId=101&tblId=DT_1KC2020"

print(f"Requesting KOSIS Comparison: {url}")
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        data = response.read().decode('utf-8')
        if data.strip().endswith(';'):
            data = data.strip()[:-1]
        fixed_data = re.sub(r'(\{|,)\s*([a-zA-Z0-9_]+)\s*:', r'\1"\2":', data)
        parsed = json.loads(fixed_data)
        
        if isinstance(parsed, dict) and 'err' in parsed:
            print("KOSIS API Error:", parsed)
            sys.exit(1)
            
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
        
        # Focus on timeline 2021.01 ~ 2026.04
        df_pivot = df_pivot[df_pivot.index >= '2021-01-01']
        print("\n=== Data Preview (including Dec 2024 collapse) ===")
        # Print late 2024 data to inspect
        late_2024 = df_pivot.loc['2024-09-01':'2025-02-01']
        print(late_2024)
        
        # Plot dual axis chart
        fig, ax1 = plt.subplots(figsize=(13, 6), dpi=300)
        
        # Primary axis - Book Index
        color_book = '#4A90E2'
        ax1.set_xlabel('연도-월', labelpad=10)
        ax1.set_ylabel('서적 출판업 생산지수', color=color_book, labelpad=10, fontweight='bold')
        line1 = ax1.plot(df_pivot.index, df_pivot['book_index'], color=color_book, linewidth=2.5, marker='o', label='서적 출판업 생산지수')
        ax1.tick_params(axis='y', labelcolor=color_book)
        ax1.grid(True, linestyle='--', alpha=0.5)
        
        # Highlight Dec 2024 on Books axis
        dec_2024_val = df_pivot.loc['2024-12-01', 'book_index']
        ax1.scatter(pd.to_datetime('2024-12-01'), dec_2024_val, color='#D0021B', s=100, zorder=5)
        ax1.annotate(f"서적 12월 급감: {dec_2024_val:.1f}", 
                     xy=(pd.to_datetime('2024-12-01'), dec_2024_val),
                     xytext=(-70, 20), textcoords='offset points',
                     arrowprops=dict(arrowstyle="->", color='#D0021B'),
                     fontweight='bold', color='#D0021B')
                     
        # Secondary axis - Total Index
        ax2 = ax1.twinx()
        color_total = '#7ED321'
        ax2.set_ylabel('서비스업 총지수 (전체 산업)', color=color_total, labelpad=10, fontweight='bold')
        line2 = ax2.plot(df_pivot.index, df_pivot['total_index'], color=color_total, linewidth=2.0, linestyle='--', marker='s', markersize=4, label='서비스업 총지수 (전체 산업)')
        ax2.tick_params(axis='y', labelcolor=color_total)
        
        # Highlight Dec 2024 on Total axis
        dec_2024_total = df_pivot.loc['2024-12-01', 'total_index']
        ax2.scatter(pd.to_datetime('2024-12-01'), dec_2024_total, color='#8B572A', s=80, zorder=5)
        ax2.annotate(f"전체산업 12월: {dec_2024_total:.1f}", 
                     xy=(pd.to_datetime('2024-12-01'), dec_2024_total),
                     xytext=(15, -20), textcoords='offset points',
                     arrowprops=dict(arrowstyle="->", color='#8B572A'),
                     fontweight='bold', color='#8B572A')

        # Combine legends
        lines = line1 + line2
        labels = [l.get_label() for l in lines]
        ax1.legend(lines, labels, loc='upper left')
        
        plt.title("서적 출판업 생산지수 vs 서비스업 총지수(전체산업) 대조 (2021 ~ 현재)\n※ 좌우 축 스케일 상이 · 원지수에는 12월 계절성 포함(YoY 차트 병행 참고)", fontsize=12, pad=14, fontweight='bold')
        
        # Format Date
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=4))
        fig.autofmt_xdate()
        
        out_path = os.path.join(REPORTS_DIR, "l1_comparison_industry.png")
        plt.tight_layout()
        plt.savefig(out_path, dpi=300)
        plt.close()
        print(f"\nSUCCESS: Saved comparison plot to {out_path}")
        
except Exception as e:
    print("Error during comparison run:", e)
    sys.exit(1)
sys.exit(0)
