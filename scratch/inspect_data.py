import os
import pandas as pd

DATA_DIR = r"D:\book-market-analysis\data"
sales_point_path = os.path.join(DATA_DIR, "l2_sales_point_trends.csv")

if os.path.exists(sales_point_path):
    df = pd.read_csv(sales_point_path)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    print("=== Aladdin Bestseller Sales Points Trends over Time ===")
    print(df.to_string())
    
    print("\n=== Comparing Year-End Sales Points ===")
    dec_2023 = df[df['date'] == '2023-12-01']['sales_point'].values
    dec_2024 = df[df['date'] == '2024-12-01']['sales_point'].values
    dec_2025 = df[df['date'] == '2025-12-01']['sales_point'].values
    
    if len(dec_2023) > 0:
        print(f"Dec 2023 Bestseller Weekly Sales Points Avg: {int(dec_2023[0]):,}")
    if len(dec_2024) > 0:
        print(f"Dec 2024 Bestseller Weekly Sales Points Avg: {int(dec_2024[0]):,}")
    if len(dec_2025) > 0:
        print(f"Dec 2025 Bestseller Weekly Sales Points Avg: {int(dec_2025[0]):,}")
        
    print("\n=== Recent Months Sales Volume (2026) ===")
    recent = df[df['date'] >= '2026-01-01']
    print(recent)
else:
    print("Sales point trends file not found.")
