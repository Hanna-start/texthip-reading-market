# CLAUDE.md — 세션 진입점 (자동 로드)

> 이 파일은 새 세션 시작 시 자동으로 읽힙니다. **새 세션을 열면 먼저 아래 "히스토리"
> 파일들을 Read 해서 이전 맥락을 복원하세요.**

## 📌 프로젝트
한국 독서시장에서 **'텍스트힙' 현상이 실제로 확인되는가**를 실측 데이터로 검증.
성격: 관찰적 검증(인과 아님). 핵심 데이터 = 검색 절대량 + DART 재무 + 텀블벅 + 독립서점.

## 🕘 히스토리 — 새 세션은 여기부터 읽기 (순서대로)
1. **[텍스트힙_재조사_과정.md](텍스트힙_재조사_과정.md)** — 이번 조사의 전 과정·논의·판단 근거
   (질문 표류 진단 → 범위 재설정 → 검색광고/텀블벅/독립서점 수집 → 종합). **가장 먼저 읽을 것.**
2. **[texthip_reading_market_report.html](texthip_reading_market_report.html)** — 현재 최신 보고서
   (원래 질문 답변: "생산 아닌 소비, 운동 아닌 취향").
2-1. **[texthip_report_rigorous_appendix.html](texthip_report_rigorous_appendix.html)** — 엄밀판 부록
   (데이터 검증·민감도·반증조건). 위 결론이 정의·가정·누락에 견디는지 검증. 모두 PASS.
2-2. **[texthip_thinking_flow_report.html](texthip_thinking_flow_report.html)** — 세션 2 사고흐름 보고서
   (서점·공식통계 편 + 보유 데이터 목록 부록). 과정.md §11과 짝.
3. **[book_market_report.html](book_market_report.html)** — 이전 보고서(유지). 단, 질문 표류 이슈
   있음(아래 "주의").
4. **[memory.md](memory.md)** — 데이터 방법·한계·재현법 상세 기록.
5. 하네스 메모리 인덱스(`~/.claude/projects/.../memory/MEMORY.md`)도 매 세션 자동 로드됨:
   - `report-question-drift.md` — 질문 표류 진단
   - `indie-and-searchvolume-findings.md` — 신규 데이터 발견
   - `official-bookstore-stats-findings.md` — 세션 2: 공식 서점통계, 공신력 데이터 간 충돌

## ✅ 현재 상태 (2026-06-04 기준, 세션 2 종료)
- 결론: 텍스트힙 = 기성 고전·세계문학 **소비 취향**(민음사 +45%, 20대 여성)으로만 확인.
  공급(독립출판 −36%, 독립서점 신규개점 −75%, 문학출판 전수 실질 −1.9%)은 무반응/위축.
- **세션 2:** 공식 서점 통계 검증 → 문체부 콘텐츠산업조사(전국 서점 ↑, 단 방식변경 의심) vs
  통계청 전국사업체조사 서울 센서스(1,440’21→1,313’23→1,326’24, 완만한 감소 후 횡보).
  **공신력 데이터끼리 방향 충돌**(방식·정의 차이), 단 **모든 통계 공통 = 서점 붐 없음.**
  핵심 한계: '독립서점'은 공식 분류에 없는 문화 개념 → 공신력+표적 동시 만족 데이터 부재.
  사용자 판단 "꼬리 물기 끝이 없다" → 정리·종료. (상세 과정.md §11)

## ⚠️ 주의 (다음 세션이 알아야 할 것)
- 기존 `book_market_report.html`은 원래 질문("텍스트힙이 시장에서 확인되나") 대신
  더 센 명제("시장이 회복했나")에 답함 → **새 보고서가 원래 질문 버전**.
- 기존 보고서 F4의 "텍스트힙 ≈0.1 소멸" 표현은 과장(실제 피크의 ~20% 정착). 보정 보류 상태.
- 데이터 한계: 문지·현대문학 등 주요 문학 브랜드는 DART 외감 비대상이라 재무 없음.

## 📂 핵심 산출물
| 종류 | 경로 |
|---|---|
| 데이터 | `data/naver_searchad_absolute.csv`, `data/texthip_absolute_volume.csv`, `data/tumblbug_publication_raw.csv`(16,625건), `data/tumblbug_yearly.csv`, `data/donne_bookstore_yearly.csv` |
| 데이터(세션2) | `data/bookstore_official_kosis.csv`(문체부 전국), `data/seoul_bookstore_kosis.csv`(통계청 서울) |
| 차트 | `data/reports/texthip_search_reality.png`, `tumblbug_decomposition.png`, `bookstore_openings.png` |
| 차트(세션2) | `data/reports/bookstore_official_vs_donne.png`, `seoul_bookstore.png` |
| 스크립트 | `scratch/fetch_naver_searchad.py`, `combine_searchvolume.py`, `fetch_tumblbug_publishing.py`, `analyze_tumblbug.py`, `plot_texthip_market.py`, `probe_literary_publishers.py`, `check_texthip_now.py` |
| 스크립트(세션2) | `scratch/fetch_bookstore_official.py`, `fetch_seoul_bookstore2.py`, `plot_bookstore_official.py`, `plot_seoul_bookstore.py`, `find_bookstore_kosis.py` |

## 🔑 인증
키는 `.secrets.env`(git-ignored)에서 `credentials.get_secret()`로 로드. 검색광고 키 3종 포함
(`NAVER_AD_API_KEY`/`NAVER_AD_SECRET_KEY`/`NAVER_AD_CUSTOMER_ID`은 개인 계정값, `.secrets.env` 참조).

## ⚙️ 재현
- 텍스트힙 검색: `python scratch/check_texthip_now.py`
- 검색광고 절대량 + 환산: `python scratch/fetch_naver_searchad.py` → `python scratch/combine_searchvolume.py`
- 텀블벅 전수 + 분석: `python scratch/fetch_tumblbug_publishing.py` → `python scratch/analyze_tumblbug.py`
- 새 보고서 차트: `python scratch/plot_texthip_market.py`

## 🔜 남은 과제
인스타 호응(썸트렌드 유료) · 독립서점 폐점율의 정부지원 영향(보류) · 텀블벅 채널이동 검증 ·
민음사 인과(북클럽) · 기존 보고서 F4 표현 보정.
