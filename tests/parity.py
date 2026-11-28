"""파이썬 엔진(MCP 서버)과 브라우저 엔진(웹 시연)이 같은 답을 내는지 질문 8개로 대조."""
import json
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from onerecipe import engine  # noqa: E402

QS = ["우리 동네 겨울철 주택화재 취약가구가 많은 곳은?", "충남에서 주택화재 위험이 큰 시군은?",
      "폭염 때 쉼터가 부족한 동네", "서울 자취방 전월세와 상권", "미세먼지 쉼터가 필요한 곳",
      "교통사고 구급출동이 많은 곳", "인천 어르신 화재 안전", "아무 관련 없는 질문"]
items = engine.load_catalog()
js = f"""
const R=require('{APP}/engine.js');
const items=require('{APP}/onerecipe/catalog_sample.json').items;
const qs={json.dumps(QS, ensure_ascii=False)};
console.log(JSON.stringify({{rec:qs.map(q=>R.recipe(q,items)),srch:['화재','폭염 쉼터','전월세'].map(q=>[R.search(q,'data',items).map(x=>x.id),R.search(q,'all',items).map(x=>x.id)])}}));
"""
out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
bad = 0
for q, j in zip(QS, out["rec"]):
    p = engine.recipe(q, items)
    for k in ("join_unit", "warnings"):
        if p.get(k) != j.get(k):
            bad += 1; print("DIFF", q, k, p.get(k), "|", j.get(k))
    ps = [(s["id"], s["action"]) for s in p["steps"]]; js_ = [(s["id"], s["action"]) for s in j["steps"]]
    if ps != js_:
        bad += 1; print("DIFF steps", q, ps, js_)
for q, (d, a) in zip(["화재", "폭염 쉼터", "전월세"], out["srch"]):
    if [x["id"] for x in engine.search(q, "data", items)] != d or [x["id"] for x in engine.search(q, "all", items)] != a:
        bad += 1; print("DIFF search", q)
print("PARITY", "OK" if bad == 0 else f"FAIL {bad}", f"({len(QS)} recipes, 3 searches x 2 modes)")
sys.exit(1 if bad else 0)
