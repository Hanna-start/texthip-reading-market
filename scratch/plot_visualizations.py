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

# Colors Harmonious Palette
colors_palette = ['#4A90E2', '#50E3C2', '#F5A623', '#D0021B', '#9013FE', '#7ED321', '#4A4A4A', '#9B9B9B', '#BD10E0']

# =====================================================================
# L1 Chart: Book Production Index Line Chart
# =====================================================================
def plot_l1():
    path = os.path.join(DATA_DIR, "l1_market_skeleton.csv")
    if not os.path.exists(path):
        print("L1 file not found.")
        return
        
    df = pd.read_csv(path)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    # Filter 2021.01 to present
    df = df[df['date'] >= '2021-01-01']
    
    plt.figure(figsize=(12, 5), dpi=300)
    plt.plot(df['date'], df['value'], color='#4A90E2', linewidth=2.5, marker='o', markersize=4, label='서적 출판업 생산지수')
    
    # Highlight Decembers (recurring seasonality anomaly)
    decembers = df[df['date'].dt.month == 12]
    plt.scatter(decembers['date'], decembers['value'], color='#D0021B', s=80, zorder=5, label='연말 생산 폭증 (12월)')
    for idx, row in decembers.iterrows():
        plt.annotate(f"{row['value']:.1f}", (row['date'], row['value']), textcoords="offset points", xytext=(0,10), ha='center', fontweight='bold', color='#D0021B', fontsize=9)
        
    plt.title("L1: 서적출판업 생산지수 월별 추이 (2021 ~ 현재)", fontsize=14, pad=15, fontweight='bold')
    plt.xlabel("연도", fontsize=11, labelpad=10)
    plt.ylabel("생산지수 (2020 = 100.0)", fontsize=11, labelpad=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend(loc='upper left', fontsize=10)
    
    # Format X Axis
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    plt.gcf().autofmt_xdate()
    
    out_path = os.path.join(REPORTS_DIR, "l1_visualization.png")
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()
    print(f"L1 visualization saved to {out_path}")


# =====================================================================
# L2 Chart: Category 100% Stacked Bar Chart
# =====================================================================
def plot_l2():
    path = os.path.join(DATA_DIR, "l2_list_presence.csv")
    if not os.path.exists(path):
        print("L2 file not found.")
        return
        
    df = pd.read_csv(path)
    
    # Pivot to get: index=date, columns=categories, values=value
    df_pivot = df.pivot(index='date', columns='metric', values='value').fillna(0)
    df_pivot.index = pd.to_datetime(df_pivot.index)
    df_pivot = df_pivot.sort_index()
    
    # Group small categories into '기타'
    top_categories = df_pivot.mean().nlargest(6).index.tolist()
    other_categories = [col for col in df_pivot.columns if col not in top_categories]
    
    df_plot = df_pivot[top_categories].copy()
    if other_categories:
        df_plot['기타'] = df_pivot[other_categories].sum(axis=1)
        
    # Standardize to ensure exactly 100% (in case of rounding)
    row_sums = df_plot.sum(axis=1)
    for col in df_plot.columns:
        df_plot[col] = (df_plot[col] / row_sums) * 100.0
        
    # Plotting 100% stacked bar chart
    ax = df_plot.plot(kind='bar', stacked=True, figsize=(14, 7), width=0.85, color=colors_palette[:len(df_plot.columns)])
    
    # Formatting Labels
    plt.title("L2: 알라딘 베스트셀러 Top 100 카테고리 구성 비중 (List Presence)", fontsize=14, pad=15, fontweight='bold')
    plt.xlabel("조회 월", fontsize=11, labelpad=10)
    plt.ylabel("구성 비중 (%)", fontsize=11, labelpad=10)
    
    # Format X dates nicely
    x_labels = [d.strftime('%Y-%m') for d in df_plot.index]
    ax.set_xticklabels(x_labels, rotation=45, ha='right', fontsize=9)
    
    # Legend outside
    plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0, fontsize=10)
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    
    out_path = os.path.join(REPORTS_DIR, "l2_visualization.png")
    plt.tight_layout()
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"L2 visualization saved to {out_path}")


# =====================================================================
# L3 Chart: Monthly Resampled Search Trends Overlay Line Chart
# =====================================================================
def plot_l3():
    path = os.path.join(DATA_DIR, "l3_naver_trends.csv")
    if not os.path.exists(path):
        print("L3 file not found.")
        return
        
    df = pd.read_csv(path)
    df['date'] = pd.to_datetime(df['date'])
    
    # Resample weekly data to monthly average for cleaner monthly display
    df_pivot = df.pivot(index='date', columns='metric', values='value')
    df_monthly = df_pivot.resample('MS').mean()
    
    # Translate metric names for beauty
    rename_dict = {
        'naver_search_general': '일반 (독서/책)',
        'naver_search_format_ebook': '전자책 (밀리/리디)',
        'naver_search_format_webnovel': '웹소설 (시리즈/카카오)',
        'naver_search_format_audiobook': '오디오북 (윌라)',
        'naver_search_format_club': '독서모임 (트레바리)',
        'naver_search_phenomenon_texthip': '텍스트힙 현상',
        'naver_search_phenomenon_bookstagram': '북스타그램 현상'
    }
    df_monthly = df_monthly.rename(columns=rename_dict)
    
    plt.figure(figsize=(14, 6), dpi=300)
    
    # Select key format trends + general + phenomenon
    target_columns = [
        '일반 (독서/책)', 
        '전자책 (밀리/리디)', 
        '웹소설 (시리즈/카카오)', 
        '독서모임 (트레바리)',
        '텍스트힙 현상'
    ]
    
    # Ensure columns exist before plotting
    plot_cols = [col for col in target_columns if col in df_monthly.columns]
    
    for idx, col in enumerate(plot_cols):
        # Apply special linewidth and highlight for '텍스트힙 현상'
        if '텍스트힙' in col:
            plt.plot(df_monthly.index, df_monthly[col], color='#9013FE', linewidth=3.5, label=col, zorder=10)
            # Annotate peak
            peak = df_monthly[col].idxmax()
            peak_val = df_monthly[col].max()
            plt.annotate(f"텍스트힙 피크 ({peak.strftime('%Y-%m')}): {peak_val:.1f}", 
                         xy=(peak, peak_val), 
                         xytext=(15, -15), 
                         textcoords='offset points',
                         arrowprops=dict(arrowstyle="->", color='#9013FE', lw=1.5),
                         fontweight='bold', color='#9013FE', fontsize=9)
        else:
            plt.plot(df_monthly.index, df_monthly[col], color=colors_palette[idx], linewidth=1.8, alpha=0.85, label=col)
            
    plt.title("L3: 책 관련 포맷 및 문화 현상 월간 검색 트렌드 (네이버 데이터랩)", fontsize=14, pad=15, fontweight='bold')
    plt.xlabel("연도", fontsize=11, labelpad=10)
    plt.ylabel("검색 상대 지수 (최대치 = 100)", fontsize=11, labelpad=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend(loc='upper left', fontsize=10)
    
    # Format X Axis
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    plt.gcf().autofmt_xdate()
    
    out_path = os.path.join(REPORTS_DIR, "l3_visualization.png")
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()
    print(f"L3 visualization saved to {out_path}")


if __name__ == "__main__":
    plot_l1()
    plot_l2()
    plot_l3()
