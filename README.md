# ONE-레시피 — 원-윈도우 결합 레시피 + MCP 시제품

질문 하나를 **결합 가능한 데이터 설계도(레시피)** 로 바꿔 주는 기능 시제품입니다.
국가데이터통합플랫폼 원-윈도우(data1window.kr)의 카탈로그 메타데이터에서 결합키(공간·시간 단위)·지역·접근 조건(무료/유료, 파일/API)을 읽고,
역할(사건·노출·취약·대비자원·생활)별로 데이터를 골라 공통 결합 단위와 경고를 내 줍니다. 같은 기능을 **MCP 서버**로 묶어 외부 AI 에이전트도 쓸 수 있게 했습니다.

- 실시간 시연: https://best5218o-ux.github.io/one-recipe-2026/
- 제1회 통합데이터플랫폼(원-윈도우) 활용 아이디어 공모전 플랫폼 기획 부문 출품용 시제품(v1, 2026-11-28)
- 원-윈도우 공식 서비스가 아닙니다.

## 구성
| 경로 | 내용 |
|---|---|
| `index.html`, `engine.js` | 웹 시연(설치 없음, 정적 페이지) — 검색 실측 · 질문→레시피 · 데이터 모드 검색 · MCP 연결 안내 |
| `onerecipe/engine.py` | 레시피 엔진(파이썬) — 웹판과 같은 규칙 |
| `onerecipe/server.py` | MCP 서버(stdio) — `search_datasets`, `get_dataset`, `suggest_recipe`, `check_access` |
| `catalog.json` | 카탈로그 표본 32건 — 원-윈도우 화면에서 2026-11-28 확인한 제목·플랫폼·요금·설명 앞부분 |
| `data/search_audit_20261128.csv` | 원-윈도우 키워드 검색 10개 질의 첫 화면 기록(데이터셋 5 + 데이터 서비스 5) |
| `tests/` | MCP 실제 호출 시험, 파이썬·웹 엔진 결과 대조 시험 |

## 실행
```bash
pip install "mcp>=1.2,<2"
python -m onerecipe.server          # MCP 서버(stdio)
python tests/test_mcp.py            # initialize → tools/list → tools/call 확인
python tests/parity.py              # 파이썬 엔진 = 웹 엔진 대조(node 필요)
```
Claude Desktop 등 MCP 클라이언트 설정:
```json
{"mcpServers": {"one-recipe": {"command": "python", "args": ["-m", "onerecipe.server"], "cwd": "<이 저장소 경로>"}}}
```

## 한계와 확장
- 표본 32건으로 동작합니다. 원-윈도우가 공식 검색 API(또는 MCP)를 열면 `onerecipe/engine.py`의 `load_catalog()`만 바꿔 전체 카탈로그로 확장합니다.
- 결합키는 메타데이터 설명의 낱말(법정동·행정동·시군구·위도/경도·월별 등)로 읽습니다. 설명이 비어 있는 5건은 제목으로만 추정하고 경고를 냅니다.
- 원-윈도우 내부 검색 백엔드를 자동으로 반복 호출하지 않습니다. 실측은 검색 화면에서 직접 확인한 결과만 씁니다.
- 인증키·개인정보를 다루지 않습니다.

## 출처
- 원-윈도우 키워드 검색 화면, 데이터 현황 화면(2026-11-28 확인)
- 원-윈도우 공지 「제1회 통합데이터플랫폼(원-윈도우) 활용 아이디어 공모전」 공고·공모요강·참고1 연계 목록(2026-11-12)
