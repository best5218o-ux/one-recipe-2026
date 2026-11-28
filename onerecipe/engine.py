"""ONE-레시피 엔진 — 원-윈도우 카탈로그 메타데이터에서 결합키를 읽어 '질문 → 결합 레시피'를 만든다.

외부 호출 없음. 카탈로그는 catalog_sample.json(원-윈도우 화면에서 확인한 표본)을 읽는다.
원-윈도우가 공식 Open API를 열면 load_catalog()만 바꾸면 된다(어댑터 자리).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent / "catalog_sample.json"

# 공간 단위 — 숫자가 작을수록 세밀하다
SPACE = [
    ("XY", "좌표(위경도)", 1, r"위도|경도|좌표|Point"),
    ("BLDG", "건물(동)", 2, r"건물|건축물|동을 기준|1동을 단위|지번"),
    ("BJD", "법정동", 3, r"법정동"),
    ("HJD", "행정동·읍면동", 3, r"행정동|읍면동"),
    ("FS", "소방서 관할", 4, r"소방관서|소방서별"),
    ("SGG", "시군구", 4, r"시군구|자치구|군·구|군구|구군|시·군"),
    ("SIDO", "시도", 5, r"시도|시·도|광역|전국"),
]
TIME = [
    ("DT", "일시", 1, r"일시|발생일|년월일|5분|1시간|실시간"),
    ("YM", "월", 2, r"월별|년월|계약년월|월평균"),
    ("Y", "연", 3, r"연도|년도|연도별|\d{4}년"),
]
ROLE_ORDER = ["사건", "노출", "취약", "대비자원", "생활"]
ROLE_HELP = {
    "사건": "무슨 일이 일어났나(발생·출동·거래)",
    "노출": "어디가 위험에 놓였나(기상·건물·환경)",
    "취약": "누가 더 다치기 쉬운가(고령·독거)",
    "대비자원": "무엇으로 막을 수 있나(시설·장비·쉼터)",
    "생활": "사람이 어디서 움직이나(유동·상권)",
}
# 질문 낱말 → 주제
TOPIC_WORDS = {
    "화재": r"화재|불|소방|주택화재",
    "폭염": r"폭염|더위|무더위|온열",
    "미세먼지": r"미세먼지|대기|초미세",
    "주거": r"전월세|월세|자취|집|주거|임대",
    "교통": r"교통사고|교통",
    "응급": r"응급|구급|병원",
    "침수": r"침수|홍수|호우",
    "상권": r"상권|창업|가게",
    "돌봄": r"노인|어르신|독거|고령",
}
NOT_DATA = ("공공누리", "KMDB")
REGIONS = {"서울": r"서울", "부산": r"부산", "대구": r"대구", "인천": r"인천", "광주": r"광주", "대전": r"대전",
           "울산": r"울산", "세종": r"세종", "경기": r"경기", "강원": r"강원", "충북": r"충청북도|충북",
           "충남": r"충청남도|충남", "전북": r"전라북도|전북", "전남": r"전라남도|전남", "경북": r"경상북도|경북",
           "경남": r"경상남도|경남", "제주": r"제주"}


def region_of(text: str) -> str:
    for name, pat in REGIONS.items():
        if re.search(pat, text):
            return name
    return "전국"  # 학습용 낱말 파일·영화 — '자료'로 분리


def load_catalog(path: Path = DATA) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["items"]


def _scan(text: str, table):
    hits = [(code, name, lv) for code, name, lv, pat in table if re.search(pat, text)]
    return sorted(hits, key=lambda h: h[2])


def tag(item: dict) -> dict:
    """설명·제목에서 결합키(공간·시간 단위), 신선도, 접근 조건을 뽑는다."""
    text = f"{item.get('title','')} {item.get('desc','')}"
    sp = _scan(text, SPACE)
    tm = _scan(text, TIME)
    years = [int(y) for y in re.findall(r"(20\d{2})년", text)]
    newest = max(years) if years else None
    access = []
    access.append("유료" if item.get("price") == "유료" else "무료")
    if item.get("sec") == "dataservice" or "API" in text:
        access.append("API(인증키 신청)")
    else:
        access.append("파일 내려받기")
    if item.get("platform") in NOT_DATA or item.get("role") == ["자료"]:
        kind = "자료(영상·낱말·사진)"
    else:
        kind = "데이터"
    return {
        "space": [{"code": c, "name": n, "level": lv} for c, n, lv in sp],
        "finest_space": sp[0][1] if sp else "미상",
        "finest_level": sp[0][2] if sp else None,
        "time": [{"code": c, "name": n} for c, n, _ in tm],
        "newest_year": newest,
        "stale": bool(newest and newest <= 2020),
        "access": access,
        "kind": kind,
        "desc_checked": item.get("desc_checked", True),
        "region": region_of(item.get("title", "")),
    }


def search(query: str, mode: str = "data", items: list[dict] | None = None, limit: int = 10) -> list[dict]:
    """mode='data'면 학습용 낱말 파일·영화를 뺀다. mode='all'이면 현재 원-윈도우처럼 섞는다."""
    items = items or load_catalog()
    words = [w for w in re.split(r"\s+", query.strip()) if w]
    out = []
    for it in items:
        text = it["title"] + " " + it.get("desc", "")
        score = sum(text.count(w) for w in words) + sum(3 for w in words if w in it["title"])
        if score == 0:
            continue
        t = tag(it)
        if mode == "data" and t["kind"] != "데이터":
            continue
        out.append({**it, "score": score, "tag": t})
    out.sort(key=lambda x: (-x["score"], x["title"]))
    return out[:limit]


def topics_of(question: str) -> list[str]:
    return [t for t, pat in TOPIC_WORDS.items() if re.search(pat, question)]


def recipe(question: str, items: list[dict] | None = None) -> dict:
    """질문 → 역할별 데이터 후보 → 공통 결합 단위 → 경고 → 처리 순서."""
    items = items or load_catalog()
    topics = topics_of(question)
    want = region_of(question)
    if not topics:
        return {"question": question, "topics": [], "steps": [], "warnings": ["질문에서 주제를 찾지 못했습니다. 예: 화재·폭염·전월세·미세먼지"]}
    cands = [it for it in items if set(it.get("topic", [])) & set(topics) and tag(it)["kind"] == "데이터"]
    picked = {}
    for role in ROLE_ORDER:
        rs = [it for it in cands if role in it.get("role", [])]
        # 같은 역할 안에서는 세밀한 공간 단위·무료·최신을 먼저
        def rank(it):
            t = tag(it)
            reg_ok = 0 if t["region"] in (want, "전국") else 1   # 질문 지역 또는 전국판 먼저
            nat = 0 if t["region"] == "전국" else 1
            return (reg_ok, nat if want == "전국" else 0, t["access"][0] == "유료", t["finest_level"] or 9, -(t["newest_year"] or 0))
        rs.sort(key=rank)
        if rs:
            picked[role] = rs[:2]
    chosen = [lst[0] for lst in picked.values()]
    levels = [tag(it)["finest_level"] for it in chosen if tag(it)["finest_level"]]
    # 가장 거친 데이터 하나가 전체 결합 단위를 끌어올리지 않게: 시도(5)는 나머지가 더 세밀하면 '참고값'으로 분리
    finer = [lv for lv in levels if lv < 5]
    reference = set()
    if finer and len(finer) < len(levels):
        reference = {it["id"] for it in chosen if tag(it)["finest_level"] == 5}
        levels = finer
    common = max(levels) if levels else None
    names = [tag(it)["finest_space"] for it in chosen if it["id"] not in reference and tag(it)["finest_level"] == common]
    common_name = "시군구" if "시군구" in names else (names[0] if names else "미상")
    warnings, steps = [], []
    regs = sorted({tag(it)["region"] for it in chosen} - {"전국"})
    if len(regs) > 1:
        warnings.append("지역 범위가 서로 다릅니다(" + "·".join(regs) + ") — 한 지역으로 맞추거나 전국판을 쓰세요. 이대로 결합하면 빈 칸만 남습니다.")
    elif regs and want != "전국" and regs[0] != want:
        warnings.append(f"질문 지역({want})과 데이터 지역({regs[0]})이 다릅니다.")
    if any(tag(it)["finest_space"] == "소방서 관할" for it in chosen):
        warnings.append("소방서 관할 구역은 시군구 경계와 다를 수 있습니다 — 관할 구역표로 다시 나누거나 시군구 합계로만 비교하세요.")
    for role, lst in picked.items():
        it = lst[0]
        t = tag(it)
        if it["id"] in reference:
            warnings.append(f"「{it['title']}」는 시도 단위라 그대로 넣으면 결합 단위가 시도까지 올라갑니다 — {common_name} 결합에서 빼고 시도 보정값(참고)으로만 붙였습니다.")
        if t["stale"]:
            warnings.append(f"「{it['title']}」 최신 연도 {t['newest_year']}년 — 오래된 기준입니다. 갱신 여부를 제공기관에 확인하세요.")
        if "유료" in t["access"]:
            free = [x["title"] for x in lst[1:] if x.get("price") != "유료"]
            warnings.append(f"「{it['title']}」 유료 — " + ("무료 대체 후보: " + ", ".join(free) if free else "비용·이용조건 확인 필요"))
        if not t["desc_checked"]:
            warnings.append(f"「{it['title']}」 설명이 비어 있어 결합키를 제목으로만 추정 — 상세 화면 확인 필요")
        if t["finest_space"] == "미상":
            warnings.append(f"「{it['title']}」 공간 단위를 메타데이터에서 읽지 못함 — 결합 전 컬럼 확인 필요")
    n = 1
    for role, lst in picked.items():
        it = lst[0]
        t = tag(it)
        how = "API 키 신청 후 호출" if any("API" in a for a in t["access"]) else "파일 내려받기"
        if it["id"] in reference:
            agg = " → 시도 보정값(참고)으로만 사용"
        elif t["finest_level"] is None:
            agg = " → 결합 전 공간 컬럼 확인"
        elif common and t["finest_level"] < common:
            agg = f" → {common_name} 단위로 집계"
        else:
            agg = ""
        if want != "전국" and t["region"] == "전국":
            agg = f" → {want}만 추출" + agg
        steps.append({"no": n, "role": role, "region": t["region"], "role_help": ROLE_HELP[role], "id": it["id"], "title": it["title"],
                      "platform": it["platform"], "space": t["finest_space"], "time": [x["name"] for x in t["time"]],
                      "access": t["access"], "action": f"{how}{agg}",
                      "alternatives": [x["title"] for x in lst[1:]]})
        n += 1
    missing = [r for r in ROLE_ORDER if r not in picked and r != "생활"]
    for r in missing:
        warnings.append(f"「{r}」 역할 데이터가 표본에 없음 — 원-윈도우 데이터 요청 게시판으로 수요 등록 제안")
    return {"question": question, "topics": topics, "region": want, "join_unit": common_name, "steps": steps,
            "warnings": warnings,
            "final": f"{common_name} 단위 표로 결합 → 역할별 지표를 표준화(0~1) → 지도·순위로 표시"}


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "우리 동네 겨울철 주택화재 취약가구가 많은 곳은?"
    print(json.dumps(recipe(q), ensure_ascii=False, indent=1))
