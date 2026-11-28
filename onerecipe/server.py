"""ONE-레시피 MCP 서버 (stdio) — AI 에이전트가 원-윈도우 카탈로그를 도구로 쓰게 하는 시제품.

실행:  python -m onerecipe.server
Claude Desktop 설정 예: {"mcpServers": {"one-recipe": {"command": "python", "args": ["-m", "onerecipe.server"]}}}

도구 4개
- search_datasets : 데이터 모드 검색(학습용 낱말 파일·영화 분리) + 결합키 배지
- get_dataset     : 한 건의 결합키·신선도·접근 조건
- suggest_recipe  : 질문 → 역할별 데이터 → 공통 결합 단위 → 경고 → 처리 순서
- check_access    : 무료/유료·파일/API·인증키 필요 여부
카탈로그는 원-윈도우 화면에서 확인한 표본(catalog_sample.json). 공식 Open API가 열리면 engine.load_catalog 만 바꾼다.
인증키·개인정보는 다루지 않는다.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import engine

mcp = FastMCP("one-recipe")


@mcp.tool()
def search_datasets(query: str, mode: str = "data", limit: int = 10) -> list[dict]:
    """원-윈도우 카탈로그 검색. mode='data'(기본)는 데이터만, 'all'은 낱말 파일·영화까지 섞어 보여 준다."""
    rows = engine.search(query, mode=mode, limit=limit)
    return [{"id": r["id"], "title": r["title"], "platform": r["platform"], "price": r["price"],
             "kind": r["tag"]["kind"], "space": r["tag"]["finest_space"], "region": r["tag"]["region"],
             "time": [t["name"] for t in r["tag"]["time"]], "access": r["tag"]["access"]} for r in rows]


@mcp.tool()
def get_dataset(dataset_id: str) -> dict:
    """데이터 한 건의 메타데이터와 결합키 태그."""
    for it in engine.load_catalog():
        if it["id"] == dataset_id:
            return {**it, "tag": engine.tag(it)}
    return {"error": f"표본 카탈로그에 {dataset_id} 없음"}


@mcp.tool()
def suggest_recipe(question: str) -> dict:
    """질문 하나를 결합 레시피(역할별 데이터·공통 결합 단위·경고·처리 순서)로 바꾼다."""
    return engine.recipe(question)


@mcp.tool()
def check_access(dataset_id: str) -> dict:
    """무료/유료, 파일/API, 인증키 신청 필요 여부."""
    for it in engine.load_catalog():
        if it["id"] == dataset_id:
            t = engine.tag(it)
            return {"id": dataset_id, "title": it["title"], "platform": it["platform"], "access": t["access"],
                    "note": "API는 제공기관 포털에서 인증키를 신청해야 합니다. 키는 이 서버에 저장하지 않습니다."}
    return {"error": f"표본 카탈로그에 {dataset_id} 없음"}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
