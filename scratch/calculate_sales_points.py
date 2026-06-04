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

def process_sales_points():
    raw_path = os.path.join(DATA_DIR, "raw", "l2_aladdin_weekly_raw.csv")
    if not os.path.exists(raw_path):
        print(f"Error: {raw_path} does not exist.")
        return
        
    df = pd.read_csv(raw_path)
    
    # 1. Group by year, month, week to find total sales points of Top 100 in each week
    weekly_sales = df.groupby(['year', 'month', 'week'])['sales_point'].sum().reset_index()
    
    # 2. Group by year, month to find the average weekly sales points for that month
    monthly_sales = weekly_sales.groupby(['year', 'month'])['sales_point'].mean().reset_index()
    monthly_sales['date'] = pd.to_datetime(monthly_sales.apply(lambda r: f"{int(r['year'])}-{int(r['month']):02d}-01", axis=1))
    monthly_sales = monthly_sales.sort_values('date')
    
    # Save the aggregated sales point data
    sales_point_path = os.path.join(DATA_DIR, "l2_sales_point_trends.csv")
    monthly_sales.to_csv(sales_point_path, index=False, encoding='utf-8-sig')
    print(f"Saved monthly average sales points to {sales_point_path}")
    print(monthly_sales.tail(12))
    
    # 3. Plot the sales point trends
    plt.figure(figsize=(12, 5), dpi=300)
    plt.fill_between(monthly_sales['date'], monthly_sales['sales_point'], color='#F5A623', alpha=0.15)
    plt.plot(monthly_sales['date'], monthly_sales['sales_point'], color='#F5A623', linewidth=2.5, marker='s', markersize=5, label='베스트셀러 Top 100 알라딘 인기지표(salesPoint) 합산 평균')

    # Annotate peak
    peak_row = monthly_sales.loc[monthly_sales['sales_point'].idxmax()]
    plt.scatter(peak_row['date'], peak_row['sales_point'], color='#D0021B', s=100, zorder=5)
    plt.annotate(f"인기지표 최고점\n({peak_row['date'].strftime('%Y년 %m월')}): {int(peak_row['sales_point']):,}",
                 xy=(peak_row['date'], peak_row['sales_point']),
                 xytext=(-80, -40),
                 textcoords='offset points',
                 arrowprops=dict(arrowstyle="->", color='#D0021B', lw=1.5),
                 fontweight='bold', color='#D0021B', fontsize=10)

    plt.title("L2: 알라딘 베스트셀러 Top 100 알라딘 인기지표(salesPoint) 월별 추이\n※ salesPoint는 알라딘의 누적·가중 인기지표이며 판매부수/매출이 아님", fontsize=12, pad=14, fontweight='bold')
    plt.xlabel("연도", fontsize=11, labelpad=10)
    plt.ylabel("주간 salesPoint 합산 평균 (인기지표)", fontsize=11, labelpad=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    
    # Format X Axis
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    plt.gca().xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    plt.gcf().autofmt_xdate()
    
    out_path = os.path.join(REPORTS_DIR, "l2_sales_point_trends.png")
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()
    print(f"Sales point visualization saved to {out_path}")

if __name__ == "__main__":
    process_sales_points()
