import os
import numpy as np
import pandas as pd

DATA_DIR = "data"
INPUT_PATH = os.path.join(DATA_DIR, "unified_longform.csv")
OUTPUT_DIR = os.path.join(DATA_DIR, "reports")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# =====================================================================
# 1. Level Shift Anomaly Detection (±2σ relative to 12-month rolling avg)
# =====================================================================
def detect_level_shifts(df_metric):
    """
    Computes a 12-month rolling mean and std, detecting points where 
    the value exceeds rolling_mean +/- 2*rolling_std.
    """
    df = df_metric.copy().sort_values('date').reset_index(drop=True)
    
    # 12-month rolling window (needs at least 3 months to avoid nan std)
    df['rolling_mean'] = df['value'].rolling(window=12, min_periods=3).mean()
    df['rolling_std'] = df['value'].rolling(window=12, min_periods=3).std()
    
    # Fill standard deviation with small value if zero to prevent division by zero
    df['rolling_std'] = df['rolling_std'].replace(0, 1e-5).fillna(1e-5)
    
    df['z_score'] = (df['value'] - df['rolling_mean']) / df['rolling_std']
    df['is_anomaly_2sigma'] = (df['z_score'].abs() >= 2.0)
    
    return df[df['is_anomaly_2sigma']]


# =====================================================================
# 2. Trend Acceleration (3 consecutive months of directional acceleration)
# =====================================================================
def detect_trend_accelerations(df_metric):
    """
    Detects 3 consecutive months of acceleration (monotonic increase or decrease 
    in differences/first derivatives).
    """
    df = df_metric.copy().sort_values('date').reset_index(drop=True)
    if len(df) < 4:
        return pd.DataFrame()
        
    # First derivative (monthly difference)
    df['diff1'] = df['value'].diff()
    # Second derivative (acceleration)
    df['diff2'] = df['diff1'].diff()
    
    anomalies = []
    
    for i in range(3, len(df)):
        # Check for 3 consecutive months of directional increase in diff1
        # (Monotonic acceleration in the same direction)
        val_0 = df.loc[i-2, 'diff1']
        val_1 = df.loc[i-1, 'diff1']
        val_2 = df.loc[i, 'diff1']
        
        # Consistent positive acceleration or negative acceleration
        is_pos_accel = (df.loc[i-2, 'diff2'] > 0) and (df.loc[i-1, 'diff2'] > 0) and (df.loc[i, 'diff2'] > 0)
        is_neg_accel = (df.loc[i-2, 'diff2'] < 0) and (df.loc[i-1, 'diff2'] < 0) and (df.loc[i, 'diff2'] < 0)
        
        if is_pos_accel or is_neg_accel:
            anomalies.append(df.iloc[i])
            
    return pd.DataFrame(anomalies)


# =====================================================================
# 3. L2 List Presence Composition Shift (Quarter-over-Quarter >= 5%p)
# =====================================================================
def detect_composition_shifts(df_l2):
    """
    Finds categories in L2 (Aladdin list presence) that shifted by 
    >= 5%p within a single quarter (3 months).
    """
    # Pivot so columns are categories and index is date
    df_pivot = df_l2.pivot(index='date', columns='metric', values='value').sort_index()
    df_pivot = df_pivot.fillna(0)
    
    shifts = []
    
    # 3-month difference (approx. a quarter)
    df_diff = df_pivot.diff(periods=3)
    
    for date, row in df_diff.iterrows():
        for cat, val in row.items():
            if abs(val) >= 5.0: # 5%p shift threshold
                orig_val = df_pivot.loc[date, cat]
                prev_val = df_pivot.shift(periods=3).loc[date, cat]
                shifts.append({
                    'date': date,
                    'category': cat,
                    'change_percentage_points': round(val, 2),
                    'previous_value': round(prev_val, 2),
                    'current_value': round(orig_val, 2),
                    'type': 'CompositionShift'
                })
                
    return pd.DataFrame(shifts)


# =====================================================================
# 4. L3 Discourse Cross-Over Points (Substitution effects)
# =====================================================================
def detect_discourse_crossovers(df_l3):
    """
    Identifies substitution points where one format/topic decreases while 
    another topic surges.
    """
    # Pivot L3 trends
    df_pivot = df_l3.pivot(index='date', columns='metric', values='value').sort_index()
    df_pivot = df_pivot.fillna(0)
    
    crossovers = []
    
    # Compare weekly differences
    df_diff = df_pivot.diff()
    
    # We compare specific substitute pairs:
    # 1. Ebook vs Webnovel vs Audiobook
    # 2. Reading (general) vs Texthip (phenomenon)
    # Check instances where signs of change are opposite and both changes are substantial
    for i in range(1, len(df_diff)):
        date = df_diff.index[i]
        
        # Test 1: Webnovel vs Ebook
        if 'naver_search_format_webnovel' in df_diff.columns and 'naver_search_format_ebook' in df_diff.columns:
            diff_webnovel = df_diff.iloc[i]['naver_search_format_webnovel']
            diff_ebook = df_diff.iloc[i]['naver_search_format_ebook']
            
            # Substantial movement in opposite directions (e.g. threshold of 5 index points)
            if (diff_webnovel * diff_ebook < 0) and (abs(diff_webnovel) >= 5.0 or abs(diff_ebook) >= 5.0):
                crossovers.append({
                    'date': date,
                    'pair': 'Webnovel vs Ebook',
                    'metric1_val': round(df_pivot.iloc[i]['naver_search_format_webnovel'], 2),
                    'metric2_val': round(df_pivot.iloc[i]['naver_search_format_ebook'], 2),
                    'metric1_diff': round(diff_webnovel, 2),
                    'metric2_diff': round(diff_ebook, 2),
                })
                
    return pd.DataFrame(crossovers)


# =====================================================================
# Main Execution Entry
# =====================================================================
def analyze_all():
    print(f"Loading unified dataset from {INPUT_PATH}...")
    if not os.path.exists(INPUT_PATH):
        print(f"Error: {INPUT_PATH} does not exist. Run data collector first.")
        return
        
    df = pd.read_csv(INPUT_PATH)
    print(f"Loaded {len(df)} records across layers: {df['layer'].unique()}")
    
    # Group by layer & metric to isolate time series
    level_anomalies = []
    accel_anomalies = []
    
    for (layer, metric), df_g in df.groupby(['layer', 'metric']):
        if len(df_g) < 3:
            continue
        # Run Level Shift Detection
        shifts = detect_level_shifts(df_g)
        if not shifts.empty:
            level_anomalies.append(shifts)
            
        # Run Trend Acceleration Detection
        accels = detect_trend_accelerations(df_g)
        if not accels.empty:
            accel_anomalies.append(accels)
            
    # Save Level Shifts
    if level_anomalies:
        df_levels = pd.concat(level_anomalies, ignore_index=True)
        levels_path = os.path.join(OUTPUT_DIR, "anomaly_level_shifts.csv")
        df_levels.to_csv(levels_path, index=False, encoding='utf-8-sig')
        print(f"Saved {len(df_levels)} level shift anomalies to {levels_path}")
        # Print summary table
        print("\n=== Level Shifts Summary (Top 10) ===")
        print(df_levels[['date', 'layer', 'metric', 'value', 'z_score']].head(10).to_string())
        
    # Save Accelerations
    if accel_anomalies:
        df_accels = pd.concat(accel_anomalies, ignore_index=True)
        accels_path = os.path.join(OUTPUT_DIR, "anomaly_trend_accelerations.csv")
        df_accels.to_csv(accels_path, index=False, encoding='utf-8-sig')
        print(f"Saved {len(df_accels)} trend acceleration anomalies to {accels_path}")
        print("\n=== Trend Accelerations Summary (Top 10) ===")
        print(df_accels[['date', 'layer', 'metric', 'value', 'diff1', 'diff2']].head(10).to_string())

    # L2 Composition Shifts
    df_l2 = df[df['layer'] == 'L2']
    if not df_l2.empty:
        df_comp = detect_composition_shifts(df_l2)
        if not df_comp.empty:
            comp_path = os.path.join(OUTPUT_DIR, "anomaly_l2_composition_shifts.csv")
            df_comp.to_csv(comp_path, index=False, encoding='utf-8-sig')
            print(f"Saved {len(df_comp)} composition shifts (>=5%p) to {comp_path}")
            print("\n=== Category Share Shifts Summary (Top 10) ===")
            print(df_comp.head(10).to_string())
            
    # L3 Discourse Crossovers
    df_l3 = df[df['layer'] == 'L3']
    if not df_l3.empty:
        df_cross = detect_discourse_crossovers(df_l3)
        if not df_cross.empty:
            cross_path = os.path.join(OUTPUT_DIR, "anomaly_l3_crossovers.csv")
            df_cross.to_csv(cross_path, index=False, encoding='utf-8-sig')
            print(f"Saved {len(df_cross)} discourse crossover intersections to {cross_path}")
            print("\n=== Search Substitution Crossovers Summary ===")
            print(df_cross.head(10).to_string())


if __name__ == "__main__":
    analyze_all()
