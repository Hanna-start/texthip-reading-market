"""DEPRECATED — superseded by scratch/analyze_categories_v2.py.

This script bundled 소설+에세이+만화 into one "순수 텍스트힙" bucket (inflating the
literary share to ~40%) and used only 4 live API snapshots. Use analyze_categories_v2.py
instead, which keeps categories separate and reads the 36-month cached raw CSV.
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
    ("2023", "8", "23년 8월 (과거 평시)"),
    ("2024", "8", "24년 8월 (노벨상 직전 / 텍스트힙 급증)"),
    ("2024", "11", "24년 11월 (노벨상 이후 / '한강' 제외)"),
    ("2025", "5", "25년 상반기 (현재 / '한강' 제외)")
]

def classify_category(cat_str):
    if not cat_str: return '기타'
    if '소설/시/희곡' in cat_str or '에세이' in cat_str or '만화' in cat_str:
        return '문학/에세이/만화 (순수 텍스트힙)'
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

print("Fetching data and filtering 'Han Kang'...")
for year, month, label in PERIODS:
    # Fetch 100 to ensure we have enough left after filtering
    url = f"http://www.aladin.co.kr/ttb/api/ItemList.aspx?ttbkey={API_KEY}&QueryType=Bestseller&SearchTarget=Book&Year={year}&Month={month}&Week=1&MaxResults=100&start=1&output=js&Version=20131101"
    
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = response.read().decode('utf-8')
            if data.strip().endswith(';'):
                data = data.strip()[:-1]
            parsed = json.loads(data)
            
            items = parsed.get('item', [])
            
            # Filter logic: completely remove if author contains '한강'
            filtered_items = [i for i in items if '한강' not in i.get('author', '')]
            
            # Take only the top 50 of the filtered list to keep the baseline standard (Top 50)
            final_items = filtered_items[:50]
            
            cat_counts = {
                '문학/에세이/만화 (순수 텍스트힙)': 0,
                '경제/자기계발 (실용)': 0,
                '인문/교양': 0,
                '수험서/학습': 0,
                '아동/청소년': 0,
                '기타': 0
            }
            
            top5 = []
            
            for idx, item in enumerate(final_items):
                cat = classify_category(item.get('categoryName', ''))
                cat_counts[cat] += 1
                
                if idx < 5:
                    top5.append({
                        'rank': idx + 1,  # Rank within the filtered list
                        'title': item.get('title', ''),
                        'author': item.get('author', ''),
                        'category': item.get('categoryName', '').split('>')[1] if '>' in item.get('categoryName', '') else item.get('categoryName', '')
                    })
                    
            top5_data[label] = top5
            
            total = len(final_items)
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

pivot_df = df_cat.pivot(index='Period', columns='Category', values='Percentage')
pivot_df = pivot_df.reindex([p[2] for p in PERIODS])

cols = [
    '문학/에세이/만화 (순수 텍스트힙)', 
    '경제/자기계발 (실용)', 
    '인문/교양', 
    '아동/청소년', 
    '수험서/학습', 
    '기타'
]
pivot_df = pivot_df[[c for c in cols if c in pivot_df.columns]]

# Plot
output_dir = "D:/book-market-analysis/data/reports"
os.makedirs(output_dir, exist_ok=True)

fig, ax = plt.subplots(figsize=(12, 7))
colors = ['#ec4899', '#3b82f6', '#10b981', '#f59e0b', '#6b7280', '#d1d5db'] # Pinkish red for real text hip
pivot_df.plot(kind='bar', stacked=True, color=colors, ax=ax, width=0.6)

plt.title("'한강' 도서 제외: 알라딘 베스트셀러 Top 50 카테고리 비중 변화 (순수 텍스트힙 검증)", fontsize=16, fontweight='bold', pad=20)
plt.xlabel('분석 시점 (노벨상 전후 비교)', fontsize=12)
plt.ylabel('점유율 (%)', fontsize=12)
plt.xticks(rotation=0)
plt.legend(title='도서 분류', bbox_to_anchor=(1.05, 1), loc='upper left')

for c in ax.containers:
    ax.bar_label(c, label_type='center', fmt='%.0f%%', fontsize=10, color='white', fontweight='bold')

plt.tight_layout()
plot_path = os.path.join(output_dir, 'texthip_filtered_trend.png')
plt.savefig(plot_path, dpi=300)
print(f"Plot saved to {plot_path}")

# Generate HTML
html_content = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>진짜 텍스트힙 검증 리포트 (노벨상 효과 배제)</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700;900&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #fdf2f8; /* pink-50 */
            --text: #1e293b;
            --primary: #db2777; /* pink-600 */
            --blue: #3b82f6;
            --white: #ffffff;
            --border: #fce7f3; /* pink-100 */
        }}
        body {{
            font-family: 'Noto Sans KR', sans-serif; background: var(--bg); color: var(--text); padding: 40px 20px; line-height: 1.6;
        }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        header {{ text-align: center; margin-bottom: 50px; }}
        h1 {{ font-size: 2.5rem; color: var(--primary); margin-bottom: 10px; font-weight: 900; letter-spacing: -1px; }}
        p.subtitle {{ font-size: 1.1rem; color: #475569; font-weight: 500; }}
        
        .alert-box {{ background: #fff1f2; border-left: 4px solid #e11d48; padding: 15px 20px; margin-bottom: 30px; border-radius: 0 8px 8px 0; }}
        .alert-box strong {{ color: #e11d48; }}
        
        .card {{
            background: var(--white); border-radius: 16px; padding: 30px; margin-bottom: 40px;
            box-shadow: 0 10px 15px -3px rgba(0,0,0,0.05); border: 1px solid var(--border);
        }}
        .card h2 {{ font-size: 1.5rem; border-bottom: 2px solid var(--primary); padding-bottom: 10px; margin-bottom: 20px; display: inline-block; color: var(--text); }}
        
        .chart-img {{ width: 100%; border-radius: 8px; border: 1px solid var(--border); }}
        
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(45%, 1fr)); gap: 20px; }}
        
        .period-box {{ background: #fff; border: 1px solid var(--border); box-shadow: 0 2px 4px rgba(0,0,0,0.02); border-radius: 12px; padding: 20px; }}
        .period-box h3 {{ color: var(--primary); font-size: 1.2rem; margin-bottom: 15px; border-bottom: 1px dashed #fbcfe8; padding-bottom: 5px; }}
        
        table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
        th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #f1f5f9; }}
        th {{ font-weight: 700; color: #64748b; background: #f8fafc; }}
        .rank {{ font-weight: 900; color: var(--primary); text-align: center; }}
        .title {{ font-weight: 700; color: #0f172a; }}
        .author {{ color: #64748b; font-size: 0.85rem; }}
        .highlight {{ background-color: #fdf2f8; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>진짜 텍스트힙 검증 리포트</h1>
            <p class="subtitle">거대한 '노벨상(한강) 효과'를 통계에서 완전히 배제했을 때의 실질 트렌드</p>
        </header>

        <div class="alert-box">
            <strong>통계 정제 기준:</strong> 노벨상 수상의 기저 효과를 제거하기 위해 24년 하반기 및 25년 데이터에서 저자가 '한강'인 모든 도서를 베스트셀러 목록에서 <strong>완전 삭제</strong>하고, 남은 도서들로만 <strong>순수 Top 50 점유율</strong>을 재계산했습니다.
        </div>

        <div class="card">
            <h2>1. '한강' 제외 후 순수 문학 점유율 추이</h2>
            <p>노벨상 효과를 제거하고 보더라도 <strong>놀라운 결과</strong>가 나타납니다. 노벨상 직전(24년 8월)에 이미 문학 점유율이 과거 대비 급증하며 텍스트힙 태동을 증명했고, 노벨상 이후(24.11~25.5)에도 한강 작가의 책을 뺀 <strong>나머지 젊은 문학 작가, 에세이 도서들이 여전히 전체 시장의 40% 이상을 굳건히 장악</strong>하며 경제/자기계발을 압도하고 있습니다.</p>
            <img class="chart-img" src="data/reports/texthip_filtered_trend.png" alt="필터링된 트렌드 차트" style="margin-top: 20px;">
        </div>

        <div class="card">
            <h2>2. 노벨상 전후: 순수 Top 5 베스트셀러의 세대교체</h2>
            <p>과거의 '자기계발서' 유행이 어떻게 다양한 '문학/에세이'로 자연스럽게 이동했는지 확인할 수 있습니다. <strong>보라색 배경</strong>은 문학/에세이 도서입니다.</p>
            <div class="grid">
"""

for label, top5 in top5_data.items():
    html_content += f"""
                <div class="period-box">
                    <h3>{label}</h3>
                    <table>
                        <tr><th width="10%">순위</th><th>도서명 / 저자</th><th width="25%">분야</th></tr>"""
    for book in top5:
        row_class = 'highlight' if '소설/시/희곡' in book['category'] or '에세이' in book['category'] or '만화' in book['category'] else ''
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

report_path = "D:/book-market-analysis/aladin_texthip_report.html"
with open(report_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML Report saved to {report_path}")
