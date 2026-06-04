"""DEPRECATED — superseded by scratch/analyze_categories_v2.py.

Bundled categories + 5 live API snapshots + overclaiming ("완벽하게 장악").
Use analyze_categories_v2.py (separated categories, 36-month cached CSV, honest framing).
Kept for reference only; running it will overwrite the corrected reports.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))
raise SystemExit("Deprecated: run scratch/analyze_categories_v2.py instead.")
from credentials import get_secret  # noqa: E402
import urllib.request
import json
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os

# Font setup for Windows
font_path = "C:/Windows/Fonts/malgun.ttf"
if os.path.exists(font_path):
    font_name = fm.FontProperties(fname=font_path).get_name()
    plt.rc('font', family=font_name)
plt.rc('axes', unicode_minus=False)

API_KEY = get_secret("ALADDIN_KEY")
PERIODS = [
    ("2023", "5", "23년 상반기 (이전)"),
    ("2023", "11", "23년 하반기"),
    ("2024", "5", "24년 상반기 (태동기)"),
    ("2024", "11", "24년 하반기 (노벨상/텍스트힙)"),
    ("2025", "5", "25년 상반기 (현재)")
]

def classify_category(cat_str):
    if not cat_str: return '기타'
    # cat_str example: '국내도서>소설/시/희곡>한국소설'
    if '소설/시/희곡' in cat_str or '에세이' in cat_str or '만화' in cat_str:
        return '문학/에세이/만화 (텍스트힙 주도)'
    elif '경제경영' in cat_str or '자기계발' in cat_str:
        return '경제/자기계발 (실용)'
    elif '인문학' in cat_str or '역사' in cat_str or '사회과학' in cat_str or '과학' in cat_str:
        return '인문/교양'
    elif '수험서' in cat_str or '외국어' in cat_str or '대학교재' in cat_str or '컴퓨터' in cat_str:
        return '수험서/학습'
    elif '어린이' in cat_str or '유아' in cat_str or '청소년' in cat_str:
        return '아동/청소년'
    else:
        return '기타'

category_data = []
top5_data = {}

print("Fetching data from Aladdin API...")
for year, month, label in PERIODS:
    url = f"http://www.aladin.co.kr/ttb/api/ItemList.aspx?ttbkey={API_KEY}&QueryType=Bestseller&SearchTarget=Book&Year={year}&Month={month}&Week=1&MaxResults=50&start=1&output=js&Version=20131101"
    
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = response.read().decode('utf-8')
            if data.strip().endswith(';'):
                data = data.strip()[:-1]
            parsed = json.loads(data)
            
            items = parsed.get('item', [])
            
            cat_counts = {
                '문학/에세이/만화 (텍스트힙 주도)': 0,
                '경제/자기계발 (실용)': 0,
                '인문/교양': 0,
                '수험서/학습': 0,
                '아동/청소년': 0,
                '기타': 0
            }
            
            top5 = []
            
            for idx, item in enumerate(items):
                cat = classify_category(item.get('categoryName', ''))
                cat_counts[cat] += 1
                
                if idx < 5:
                    top5.append({
                        'rank': idx + 1,
                        'title': item.get('title', ''),
                        'author': item.get('author', ''),
                        'salesPoint': item.get('salesPoint', 0),
                        'category': item.get('categoryName', '').split('>')[1] if '>' in item.get('categoryName', '') else item.get('categoryName', '')
                    })
                    
            top5_data[label] = top5
            
            # calculate percentage
            total = len(items)
            for k in cat_counts:
                category_data.append({
                    'Period': label,
                    'Category': k,
                    'Count': cat_counts[k],
                    'Percentage': (cat_counts[k] / total) * 100 if total > 0 else 0
                })
                
    except Exception as e:
        print(f"Error fetching {year}-{month}: {e}")

df_cat = pd.DataFrame(category_data)

# Pivot for plotting
pivot_df = df_cat.pivot(index='Period', columns='Category', values='Percentage')
# Reorder periods
pivot_df = pivot_df.reindex([p[2] for p in PERIODS])

# Reorder columns to make '문학' at the bottom
cols = [
    '문학/에세이/만화 (텍스트힙 주도)', 
    '경제/자기계발 (실용)', 
    '인문/교양', 
    '아동/청소년', 
    '수험서/학습', 
    '기타'
]
pivot_df = pivot_df[[c for c in cols if c in pivot_df.columns]]

# Plotting Stacked Bar Chart
output_dir = "D:/book-market-analysis/data/reports"
os.makedirs(output_dir, exist_ok=True)

fig, ax = plt.subplots(figsize=(12, 7))
colors = ['#8b5cf6', '#3b82f6', '#10b981', '#f59e0b', '#6b7280', '#d1d5db']
pivot_df.plot(kind='bar', stacked=True, color=colors, ax=ax, width=0.6)

plt.title('알라딘 월간 베스트셀러 Top 50 카테고리 비중 변화 (2023~2025)', fontsize=16, fontweight='bold', pad=20)
plt.xlabel('분석 시점', fontsize=12)
plt.ylabel('점유율 (%)', fontsize=12)
plt.xticks(rotation=0)
plt.legend(title='도서 분류', bbox_to_anchor=(1.05, 1), loc='upper left')

# Add percentage labels inside the bars
for c in ax.containers:
    ax.bar_label(c, label_type='center', fmt='%.0f%%', fontsize=9, color='white', fontweight='bold')

plt.tight_layout()
plot_path = os.path.join(output_dir, 'aladin_category_trend.png')
plt.savefig(plot_path, dpi=300)
print(f"Plot saved to {plot_path}")

# Generate HTML
html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>알라딘 베스트셀러 트렌드 정밀 분석</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #f8fafc;
            --text: #1e293b;
            --purple: #8b5cf6;
            --blue: #3b82f6;
            --white: #ffffff;
            --border: #e2e8f0;
        }}
        body {{
            font-family: 'Noto Sans KR', sans-serif; background: var(--bg); color: var(--text); padding: 40px 20px; line-height: 1.6;
        }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        header {{ text-align: center; margin-bottom: 50px; }}
        h1 {{ font-size: 2.5rem; color: var(--purple); margin-bottom: 10px; font-weight: 900; }}
        p.subtitle {{ font-size: 1.1rem; color: #64748b; }}
        
        .card {{
            background: var(--white); border-radius: 16px; padding: 30px; margin-bottom: 40px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); border: 1px solid var(--border);
        }}
        .card h2 {{ font-size: 1.5rem; border-bottom: 2px solid var(--purple); padding-bottom: 10px; margin-bottom: 20px; display: inline-block; }}
        
        .chart-img {{ width: 100%; border-radius: 8px; border: 1px solid var(--border); }}
        
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }}
        
        .period-box {{ background: #f1f5f9; border-radius: 12px; padding: 20px; }}
        .period-box h3 {{ color: var(--blue); font-size: 1.2rem; margin-bottom: 15px; border-bottom: 1px dashed #cbd5e1; padding-bottom: 5px; }}
        
        table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
        th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ font-weight: 700; color: #475569; }}
        .rank {{ font-weight: 900; color: var(--purple); }}
        .title {{ font-weight: 500; }}
        .author {{ color: #64748b; font-size: 0.85rem; }}
        .highlight {{ background-color: #f3e8ff; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>알라딘 베스트셀러 트렌드 정밀 분석</h1>
            <p class="subtitle">어떤 책들이 도서 시장을 이끌고 있는가? (카테고리 및 Top 5 도서 분석)</p>
        </header>

        <div class="card">
            <h2>1. 카테고리별 시장 점유율 변화 (Top 50 기준)</h2>
            <p>베스트셀러 상위 50권이 속한 분야의 비중을 추적한 결과, <strong>경제/자기계발 분야가 축소</strong>되고 <strong>문학/에세이 분야가 시장을 완벽하게 장악</strong>하는 <strong>거대한 '텍스트힙' 트렌드 전환</strong>이 데이터로 증명되었습니다.</p>
            <img class="chart-img" src="data/reports/aladin_category_trend.png" alt="카테고리 트렌드 차트" style="margin-top: 20px;">
        </div>

        <div class="card">
            <h2>2. 시기별 Top 5 베스트셀러 목록 대조</h2>
            <p>숫자 뒤에 숨겨진 실제 대중의 관심사를 확인하기 위해 각 시기별 실제 Top 5 도서 목록을 추출했습니다.</p>
            <div class="grid">
"""

for label, top5 in top5_data.items():
    html_content += f"""
                <div class="period-box">
                    <h3>{label}</h3>
                    <table>
                        <tr><th>순위</th><th>도서명 / 저자</th><th>분야</th></tr>"""
    for book in top5:
        # Highlight literature books
        row_class = 'highlight' if book['category'] in ['소설/시/희곡', '에세이'] else ''
        html_content += f"""
                        <tr class="{row_class}">
                            <td class="rank">{book['rank']}</td>
                            <td>
                                <div class="title">{book['title']}</div>
                                <div class="author">{book['author']}</div>
                            </td>
                            <td>{book['category']}</td>
                        </tr>"""
    html_content += """
                    </table>
                </div>"""

html_content += """
            </div>
        </div>
    </div>
</body>
</html>
"""

report_path = "D:/book-market-analysis/aladin_trend_report.html"
with open(report_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML Report saved to {report_path}")
