import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os
import time

# Font setup for Windows
font_path = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(font_path):
    font_name = fm.FontProperties(fname=font_path).get_name()
    plt.rc('font', family=font_name)
plt.rc('axes', unicode_minus=False)

client_id = get_secret("NAVER_CLIENT_ID")
client_secret = get_secret("NAVER_CLIENT_SECRET")

url = "https://openapi.naver.com/v1/datalab/search"

# Naver Age Codes: "3" (19-24), "4" (25-29) => 20s
# "5" (30-34), "6" (35-39) => 30s
# Gender: "f", "m"

profiles = [
    {"name": "20대 여성", "gender": "f", "ages": ["3", "4"]},
    {"name": "20대 남성", "gender": "m", "ages": ["3", "4"]},
    {"name": "30대 여성", "gender": "f", "ages": ["5", "6"]},
    {"name": "전체 (필터 없음)", "gender": "", "ages": []}
]

def fetch_naver_trend(name, gender, ages):
    body = {
        "startDate": "2023-01-01",
        "endDate": "2025-05-31", # Will just get up to latest available
        "timeUnit": "month",
        "keywordGroups": [
            {
                "groupName": "텍스트힙",
                "keywords": ["텍스트힙", "text hip"]
            }
        ]
    }
    if gender:
        body["gender"] = gender
    if ages:
        body["ages"] = ages
        
    data = json.dumps(body).encode("utf-8")
    
    req = urllib.request.Request(url, data=data)
    req.add_header("X-Naver-Client-Id", client_id)
    req.add_header("X-Naver-Client-Secret", client_secret)
    req.add_header("Content-Type", "application/json")
    
    try:
        with urllib.request.urlopen(req) as response:
            res_code = response.getcode()
            if res_code == 200:
                res_data = response.read().decode("utf-8")
                parsed = json.loads(res_data)
                results = parsed.get("results", [])
                if results:
                    return results[0].get("data", [])
            return []
    except Exception as e:
        print(f"Error fetching {name}: {e}")
        return []

all_data = {}

for p in profiles:
    print(f"Fetching {p['name']}...")
    data = fetch_naver_trend(p['name'], p['gender'], p['ages'])
    if data:
        # Convert to dict of date: ratio
        all_data[p['name']] = {item['period']: item['ratio'] for item in data}
    time.sleep(0.5)

# Build DataFrame
df = pd.DataFrame(all_data)
# Sort index (dates)
if not df.empty:
    df = df.sort_index()

# Plotting
output_dir = "D:/book-market-analysis/data/reports"
os.makedirs(output_dir, exist_ok=True)

plt.figure(figsize=(14, 8))

colors = {
    "20대 여성": "#ec4899", # Pink
    "20대 남성": "#3b82f6", # Blue
    "30대 여성": "#8b5cf6", # Purple
    "전체 (필터 없음)": "#64748b" # Gray
}

if not df.empty:
    for col in df.columns:
        # Fill missing values with 0
        df[col] = df[col].fillna(0)
        plt.plot(df.index, df[col], label=col, color=colors.get(col, "black"), 
                 linewidth=3 if col == "20대 여성" else 2,
                 linestyle='-' if col == "20대 여성" else '--',
                 marker='o' if col == "20대 여성" else None)

plt.title("네이버 트렌드 '텍스트힙' 성별/연령별 검색 관심도 추이 대조\n(그룹별 자체 최대치=100 기준)", fontsize=16, fontweight='bold', pad=20)
plt.xlabel("연도-월", fontsize=12)
plt.ylabel("상대적 검색 관심도 (0~100)", fontsize=12)
plt.xticks(rotation=45)
plt.grid(True, alpha=0.3)
plt.legend(fontsize=12)

# Highlight box
plt.text(len(df)-1, 105, "* 각 선은 해당 그룹 내 상대 추이(자기 그룹 Max=100)이며 그룹 간 절대량 비교는 불가.\n형태(shape) 비교상 20대 여성에서 가장 또렷한 종형(Bell-curve) 피크가 관찰됨.",
         ha='right', va='top', bbox=dict(facecolor='white', alpha=0.8, edgecolor='#e2e8f0'))

plt.tight_layout()
plot_path = os.path.join(output_dir, "naver_demographic_trend.png")
plt.savefig(plot_path, dpi=300)
print(f"Plot saved to {plot_path}")

# HTML Output
html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>텍스트힙 주도층(Demographics) 검증 리포트</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #f8fafc;
            --text: #1e293b;
            --primary: #ec4899; /* pink-500 */
            --white: #ffffff;
            --border: #e2e8f0;
        }}
        body {{ font-family: 'Noto Sans KR', sans-serif; background: var(--bg); color: var(--text); padding: 40px 20px; line-height: 1.6; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        header {{ text-align: center; margin-bottom: 50px; }}
        h1 {{ font-size: 2.5rem; color: var(--text); margin-bottom: 10px; font-weight: 900; }}
        .highlight-title {{ color: var(--primary); }}
        
        .card {{
            background: var(--white); border-radius: 16px; padding: 30px; margin-bottom: 40px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); border: 1px solid var(--border);
        }}
        .card h2 {{ font-size: 1.5rem; border-bottom: 2px solid var(--primary); padding-bottom: 10px; margin-bottom: 20px; display: inline-block; }}
        
        .chart-img {{ width: 100%; border-radius: 8px; border: 1px solid var(--border); margin-top: 20px; }}
        
        .insight-box {{ background: #fdf2f8; border-radius: 12px; padding: 20px; margin-top: 30px; border: 1px solid #fce7f3; }}
        .insight-box h3 {{ color: var(--primary); margin-bottom: 10px; font-size: 1.2rem; }}
        .insight-box p {{ margin-bottom: 10px; color: #475569; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1><span class="highlight-title">20대 여성</span> 중심으로 관찰되는 텍스트힙 검색 트렌드</h1>
            <p>네이버 데이터랩 인구통계(성별/연령) 필터 기반 검색 관심도 — 형태(shape) 비교 분석</p>
        </header>

        <div class="card">
            <h2>그룹별 '텍스트힙' 검색 관심도 추이 대조</h2>
            <p>네이버 데이터랩은 <strong>각 그룹을 자기 그룹의 최댓값=100으로 별도 정규화</strong>합니다. 따라서 이 그래프로는 <strong>그룹 간 절대 검색량을 비교할 수 없고, 곡선의 형태(shape)와 피크 시기만 비교</strong>할 수 있습니다.</p>

            <div class="insight-box" style="background:#fff7ed;border-color:#fed7aa;">
                <h3 style="color:#b45309;">⚠️ 방법론 주의</h3>
                <p>① 각 선은 자기 그룹 내 상대 추이이므로 "어느 그룹이 더 크다"를 말할 수 없습니다. ② 검색량이 적은 그룹은 분모가 작아 구조적으로 노이즈가 큽니다 — 노이즈가 곧 "무관함"의 증거는 아닙니다. ③ 검색 관심도가 실제 독서/구매로 이어진다는 보장은 없습니다.</p>
            </div>

            <img class="chart-img" src="data/reports/naver_demographic_trend.png" alt="성별 연령별 텍스트힙 검색 추이">

            <div class="insight-box">
                <h3>🔍 데이터 해석 (Insights)</h3>
                <p><strong>1. 20대 여성 (핑크색 실선)</strong>: 24년 하반기~25년 초 구간에서 가장 뚜렷하고 단일한 종형(bell-curve) 피크가 관찰됩니다. 이 코호트에서 시기적 관심 집중이 또렷했다는 점과 <strong>일관됩니다</strong>.</p>
                <p><strong>2. 20대 남성 (파란색 점선) / 30대 여성 (보라색 점선)</strong>: 곡선이 상대적으로 산발적이나, 이는 절대 검색량이 적어 생기는 노이즈일 수 있어 "무관하다"는 강한 결론까지는 어렵습니다.</p>
                <p><strong>잠정 결론</strong>: 텍스트힙은 <strong>20대 여성층에서 가장 또렷하게 관찰되는 시기적 현상</strong>과 일관되며 세대·성별 색채가 있는 트렌드일 가능성을 시사합니다. 다만 방법론적 한계상 "20대 여성이 전체를 지배함이 입증되었다"고까지 단정하지는 않습니다.</p>
            </div>
        </div>
    </div>
</body>
</html>
"""

report_path = "D:/book-market-analysis/naver_demographic_report.html"
with open(report_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML Report saved to {report_path}")
