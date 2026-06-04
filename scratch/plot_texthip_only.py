import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Set Korean font for Windows
plt.rc('font', family='Malgun Gothic')
plt.rc('axes', unicode_minus=False)

DATA_DIR = r"D:\book-market-analysis\data"
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

def plot_texthip_only():
    path = os.path.join(DATA_DIR, "l3_naver_trends.csv")
    if not os.path.exists(path):
        print("L3 data file not found.")
        return
        
    df = pd.read_csv(path)
    df['date'] = pd.to_datetime(df['date'])
    
    # Filter only for phenomenon_texthip
    df_texthip = df[df['metric'] == 'naver_search_phenomenon_texthip'].copy()
    df_texthip = df_texthip.sort_values('date')
    
    # Resample weekly to monthly average for cleaner rendering
    df_texthip.set_index('date', inplace=True)
    df_monthly = df_texthip['value'].resample('MS').mean()
    
    plt.figure(figsize=(12, 5), dpi=300)
    
    # Highlight area below line for aesthetics
    plt.fill_between(df_monthly.index, df_monthly.values, color='#9013FE', alpha=0.15)
    plt.plot(df_monthly.index, df_monthly.values, color='#9013FE', linewidth=3.0, marker='o', markersize=5, label='텍스트힙 (Text-Hip) 검색 지수')
    
    # Annotate peak
    peak_date = df_monthly.idxmax()
    peak_val = df_monthly.max()
    plt.scatter(peak_date, peak_val, color='#D0021B', s=100, zorder=5)
    plt.annotate(f"역대 최대 관심도 피크\n({peak_date.strftime('%Y년 %m월')}): {peak_val:.1f}", 
                 xy=(peak_date, peak_val), 
                 xytext=(30, -20), 
                 textcoords='offset points',
                 arrowprops=dict(arrowstyle="->", color='#D0021B', lw=1.5),
                 fontweight='bold', color='#D0021B', fontsize=10)
                 
    plt.title("디지털 검색 담론: '텍스트힙(Text-Hip)' 트렌드 월별 추이", fontsize=14, pad=15, fontweight='bold')
    plt.xlabel("연도", fontsize=11, labelpad=10)
    plt.ylabel("네이버 검색어 상대 지수 (최대치 = 100)", fontsize=11, labelpad=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    
    # Format X Axis
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    plt.gcf().autofmt_xdate()
    
    out_path = os.path.join(REPORTS_DIR, "texthip_only_visualization.png")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Texthip-only chart saved to {out_path}")

if __name__ == "__main__":
    plot_texthip_only()
