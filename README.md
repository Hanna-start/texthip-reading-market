# 텍스트힙은 한국 독서시장에서 확인되는가?
### Does "Text-Hip" actually show up in Korea's reading market?

> **관찰적 데이터 검증 (인과 아님).** "책 읽는 게 멋지다"는 담론(텍스트힙)이 실제 시장 *행동*으로
> 나타나는지를, 검색·재무·크라우드펀딩·서점 통계 등 다층 실측 데이터로 검증한 기록.

---

## 🎯 결론 (Conclusion)

**텍스트힙은 '책을 만드는 쪽(공급)'에는 흔적이 없다. 기존 고전·세계문학을 '소비하는 좁은 취향'으로만 확인된다.**
더 정확히는 — *더 많은 사람이 책을 읽게 된 현상(확산)*이 아니라, *이미 책을 좋아하던 사람들이 더 깊이 즐기고
정체성으로 삼은 현상(심화)*이다. **생산이 아닌 소비, 운동이 아닌 취향.**

> In one line: text-hip is **real but narrow** — a *consumption taste* for existing classics/world-literature
> (visible mainly in the 민음사/Minumsa channel and among women in their 20s), **not** a production/supply
> revival. Depth among the already-engaged, not breadth to new readers.

| 신호 | 값 | 방향 |
|---|---|---|
| 민음사 매출 (’23→’25, 고전·세계문학, 한강 무관) | **+45%** | 🟢 유일한 양성 신호 |
| 텀블벅 문학 독립출판 (’21→’25) | **−36%** | 🔴 공급 위축 |
| 독립서점 연간 신규개점 (’18→’25) | **143 → 36** | 🔴 창업 둔화 |
| 문학 출판사 전수 매출 (한강 제외, 실질) | **−1.9%** | 🔴 횡보·역성장 |
| '텍스트힙' 월 검색 (피크→현재) | **~9,300 → ~2,060** | ⚪ 피크에도 민음사의 1/10 (니치) |

---

## 📊 핵심 그래프 (Key Figures)

![검색 절대량](data/reports/texthip_search_reality.png)
*'텍스트힙'은 피크에서조차 니치 검색어였다.*

![텀블벅 분해](data/reports/tumblbug_decomposition.png)
*2023년 출판펀딩 폭증은 '전자책·템플릿'(디지털 부업)이고, 진짜 문학 독립출판은 −36%.*

![지역별 서점 증감](data/reports/region_bookstore_change.png)
*공식 통계(통계청 센서스)로 본 17개 시도 서점 증감 — 어디서도 텍스트힙발 서점 붐은 없다.*

---

## 📄 리포트 (Reports — open the HTML files)

| 파일 | 내용 |
|---|---|
| **`texthip_comprehensive_report.html`** | **종합판** — 아래 모두를 하나로 합친 최종 리포트 (먼저 볼 것) |
| `texthip_reading_market_report.html` | 결론판 — 원래 질문에 대한 답 |
| `texthip_report_rigorous_appendix.html` | 엄밀판 — 무결성·민감도·반증조건 검증 (모두 PASS) |
| `texthip_thinking_flow_report.html` | 사고흐름판 — 공식 서점 통계 재검증, "어떻게 의심하며 따라갔나" |
| `텍스트힙_재조사_과정.md` | 전 과정·판단 근거 기록 |

---

## 🧪 데이터 출처 (Data Sources)

- **네이버 검색광고 API / 데이터랩** — 검색 절대량·성연령 추이
- **금융감독원 DART** — 출판사 매출·재고 (감사보고서)
- **텀블벅** 출판 크라우드펀딩 — 16,625건 전수 (집계본만 공개; 원시 데이터는 미republish)
- **동네서점 트렌드 리포트 2025** (bookshopmap, 주식회사 동네서점) — 독립서점 운영수·신규개점
- **문화체육관광부 「콘텐츠산업조사」** (KOSIS) — 서점 사업체수·매출 (국가승인통계)
- **통계청 「전국사업체조사」** (KOSIS) — 시도별 서점 사업체수 센서스

> ⚠️ **원시 스크래핑 데이터(텀블벅 전수·알라딘 raw)는 제3자 출처라 공개에서 제외**했습니다.
> 아래 스크립트로 재현할 수 있습니다.

---

## ⚙️ 재현 (Reproduce)

API 키는 코드에 하드코딩되어 있지 않습니다. `.secrets.env.example`을 `.secrets.env`로 복사해
본인 키를 채우세요 (`credentials.py`가 로드). **`.secrets.env`는 절대 커밋되지 않습니다.**

```bash
cp .secrets.env.example .secrets.env   # 본인 API 키 입력
python scratch/fetch_naver_searchad.py        # 검색 절대량
python scratch/fetch_tumblbug_publishing.py   # 텀블벅 전수 (원시 데이터 재생성)
python scratch/fetch_bookstore_official.py    # 문체부 서점 통계 (전국)
python scratch/fetch_seoul_bookstore2.py      # 통계청 서울 서점 센서스
python scratch/fetch_region_bookstore2.py     # 통계청 17개 시도 서점
```

---

## ⚖️ 한계 (Limitations)

- **관찰적 분석** — 통제집단 없음. 인과가 아닌 시점 정합성만 말한다.
- **대용지표** — 검색 ≠ 구매. 각 데이터는 한 플랫폼/집계의 표본·정의다.
- **'독립서점'은 공식 통계에 없는 개념** — 공식 데이터는 '전체 서점'만, 독립서점만 분리 불가.
- **공신력 데이터끼리도 어긋남** — 문체부(↑) vs 통계청(↓): 조사 방식·정의 차이. 둘 다 "서점 붐 없음"엔 일치.

---

*관찰적 검증 · 2026. 결론의 방향은 견고하되, 강도는 과신하지 않는다 ("공급 무반응"은 강하게, "민음사 인과"는 약하게).*
