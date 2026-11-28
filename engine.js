// ONE-레시피 엔진 (브라우저판) — onerecipe/engine.py 와 같은 규칙. tests/parity.mjs 로 두 판 결과를 대조한다.
(function (root) {
  const SPACE = [
    ["XY", "좌표(위경도)", 1, /위도|경도|좌표|Point/],
    ["BLDG", "건물(동)", 2, /건물|건축물|동을 기준|1동을 단위|지번/],
    ["BJD", "법정동", 3, /법정동/],
    ["HJD", "행정동·읍면동", 3, /행정동|읍면동/],
    ["FS", "소방서 관할", 4, /소방관서|소방서별/],
    ["SGG", "시군구", 4, /시군구|자치구|군·구|군구|구군|시·군/],
    ["SIDO", "시도", 5, /시도|시·도|광역|전국/],
  ];
  const TIME = [
    ["DT", "일시", 1, /일시|발생일|년월일|5분|1시간|실시간/],
    ["YM", "월", 2, /월별|년월|계약년월|월평균/],
    ["Y", "연", 3, /연도|년도|연도별|\d{4}년/],
  ];
  const ROLE_ORDER = ["사건", "노출", "취약", "대비자원", "생활"];
  const ROLE_HELP = {
    "사건": "무슨 일이 일어났나(발생·출동·거래)", "노출": "어디가 위험에 놓였나(기상·건물·환경)",
    "취약": "누가 더 다치기 쉬운가(고령·독거)", "대비자원": "무엇으로 막을 수 있나(시설·장비·쉼터)",
    "생활": "사람이 어디서 움직이나(유동·상권)",
  };
  const TOPIC_WORDS = {
    "화재": /화재|불|소방|주택화재/, "폭염": /폭염|더위|무더위|온열/, "미세먼지": /미세먼지|대기|초미세/,
    "주거": /전월세|월세|자취|집|주거|임대/, "교통": /교통사고|교통/, "응급": /응급|구급|병원/,
    "침수": /침수|홍수|호우/, "상권": /상권|창업|가게/, "돌봄": /노인|어르신|독거|고령/,
  };
  const NOT_DATA = ["공공누리", "KMDB"];
  const REGIONS = [["서울", /서울/], ["부산", /부산/], ["대구", /대구/], ["인천", /인천/], ["광주", /광주/],
    ["대전", /대전/], ["울산", /울산/], ["세종", /세종/], ["경기", /경기/], ["강원", /강원/],
    ["충북", /충청북도|충북/], ["충남", /충청남도|충남/], ["전북", /전라북도|전북/], ["전남", /전라남도|전남/],
    ["경북", /경상북도|경북/], ["경남", /경상남도|경남/], ["제주", /제주/]];

  function regionOf(text) { for (const [n, p] of REGIONS) if (p.test(text)) return n; return "전국"; }
  function scan(text, table) {
    return table.filter(r => r[3].test(text)).map(r => ({ code: r[0], name: r[1], level: r[2] }))
      .sort((a, b) => a.level - b.level);
  }
  function tag(item) {
    const text = `${item.title || ""} ${item.desc || ""}`;
    const sp = scan(text, SPACE), tm = scan(text, TIME);
    const years = [...text.matchAll(/(20\d{2})년/g)].map(m => +m[1]);
    const newest = years.length ? Math.max(...years) : null;
    const access = [item.price === "유료" ? "유료" : "무료",
      (item.sec === "dataservice" || text.includes("API")) ? "API(인증키 신청)" : "파일 내려받기"];
    const kind = (NOT_DATA.includes(item.platform) || (item.role || []).join() === "자료") ? "자료(영상·낱말·사진)" : "데이터";
    return {
      space: sp, finest_space: sp.length ? sp[0].name : "미상", finest_level: sp.length ? sp[0].level : null,
      time: tm.map(t => ({ code: t.code, name: t.name })), newest_year: newest, stale: !!(newest && newest <= 2020),
      access, kind, desc_checked: item.desc_checked !== false, region: regionOf(item.title || ""),
    };
  }
  function count(hay, w) { let n = 0, i = 0; while ((i = hay.indexOf(w, i)) !== -1) { n++; i += w.length; } return n; }
  function search(query, mode, items, limit = 10) {
    const words = query.trim().split(/\s+/).filter(Boolean);
    const out = [];
    for (const it of items) {
      const text = it.title + " " + (it.desc || "");
      const score = words.reduce((s, w) => s + count(text, w), 0) + words.reduce((s, w) => s + (it.title.includes(w) ? 3 : 0), 0);
      if (!score) continue;
      const t = tag(it);
      if (mode === "data" && t.kind !== "데이터") continue;
      out.push({ ...it, score, tag: t });
    }
    out.sort((a, b) => (b.score - a.score) || (a.title < b.title ? -1 : a.title > b.title ? 1 : 0));
    return out.slice(0, limit);
  }
  function topicsOf(q) { return Object.keys(TOPIC_WORDS).filter(k => TOPIC_WORDS[k].test(q)); }

  function recipe(question, items) {
    const topics = topicsOf(question), want = regionOf(question);
    if (!topics.length) return { question, topics: [], steps: [], warnings: ["질문에서 주제를 찾지 못했습니다. 예: 화재·폭염·전월세·미세먼지"] };
    const cands = items.filter(it => (it.topic || []).some(t => topics.includes(t)) && tag(it).kind === "데이터");
    const picked = {};
    const rankKey = it => {
      const t = tag(it);
      return [(t.region === want || t.region === "전국") ? 0 : 1, want === "전국" ? (t.region === "전국" ? 0 : 1) : 0,
        t.access[0] === "유료" ? 1 : 0, t.finest_level || 9, -(t.newest_year || 0)];
    };
    const cmp = (a, b) => { const x = rankKey(a), y = rankKey(b); for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; };
    for (const role of ROLE_ORDER) {
      const rs = cands.filter(it => (it.role || []).includes(role)).sort(cmp);
      if (rs.length) picked[role] = rs.slice(0, 2);
    }
    const chosen = Object.values(picked).map(l => l[0]);
    let levels = chosen.map(it => tag(it).finest_level).filter(Boolean);
    const finer = levels.filter(l => l < 5);
    let reference = new Set();
    if (finer.length && finer.length < levels.length) {
      reference = new Set(chosen.filter(it => tag(it).finest_level === 5).map(it => it.id));
      levels = finer;
    }
    const common = levels.length ? Math.max(...levels) : null;
    const names = chosen.filter(it => !reference.has(it.id) && tag(it).finest_level === common).map(it => tag(it).finest_space);
    const commonName = names.includes("시군구") ? "시군구" : (names[0] || "미상");
    const warnings = [], steps = [];
    const regs = [...new Set(chosen.map(it => tag(it).region))].filter(r => r !== "전국").sort();
    if (regs.length > 1) warnings.push(`지역 범위가 서로 다릅니다(${regs.join("·")}) — 한 지역으로 맞추거나 전국판을 쓰세요. 이대로 결합하면 빈 칸만 남습니다.`);
    else if (regs.length && want !== "전국" && regs[0] !== want) warnings.push(`질문 지역(${want})과 데이터 지역(${regs[0]})이 다릅니다.`);
    if (chosen.some(it => tag(it).finest_space === "소방서 관할")) warnings.push("소방서 관할 구역은 시군구 경계와 다를 수 있습니다 — 관할 구역표로 다시 나누거나 시군구 합계로만 비교하세요.");
    for (const [role, lst] of Object.entries(picked)) {
      const it = lst[0], t = tag(it);
      if (reference.has(it.id)) warnings.push(`「${it.title}」는 시도 단위라 그대로 넣으면 결합 단위가 시도까지 올라갑니다 — ${commonName} 결합에서 빼고 시도 보정값(참고)으로만 붙였습니다.`);
      if (t.stale) warnings.push(`「${it.title}」 최신 연도 ${t.newest_year}년 — 오래된 기준입니다. 갱신 여부를 제공기관에 확인하세요.`);
      if (t.access.includes("유료")) {
        const free = lst.slice(1).filter(x => x.price !== "유료").map(x => x.title);
        warnings.push(`「${it.title}」 유료 — ` + (free.length ? "무료 대체 후보: " + free.join(", ") : "비용·이용조건 확인 필요"));
      }
      if (!t.desc_checked) warnings.push(`「${it.title}」 설명이 비어 있어 결합키를 제목으로만 추정 — 상세 화면 확인 필요`);
      if (t.finest_space === "미상") warnings.push(`「${it.title}」 공간 단위를 메타데이터에서 읽지 못함 — 결합 전 컬럼 확인 필요`);
    }
    let n = 1;
    for (const [role, lst] of Object.entries(picked)) {
      const it = lst[0], t = tag(it);
      const how = t.access.some(a => a.includes("API")) ? "API 키 신청 후 호출" : "파일 내려받기";
      let agg;
      if (reference.has(it.id)) agg = " → 시도 보정값(참고)으로만 사용";
      else if (t.finest_level === null) agg = " → 결합 전 공간 컬럼 확인";
      else if (common && t.finest_level < common) agg = ` → ${commonName} 단위로 집계`;
      else agg = "";
      if (want !== "전국" && t.region === "전국") agg = ` → ${want}만 추출` + agg;
      steps.push({ no: n++, role, region: t.region, role_help: ROLE_HELP[role], id: it.id, title: it.title, platform: it.platform,
        space: t.finest_space, time: t.time.map(x => x.name), access: t.access, action: how + agg,
        alternatives: lst.slice(1).map(x => x.title) });
    }
    for (const r of ROLE_ORDER) if (!picked[r] && r !== "생활") warnings.push(`「${r}」 역할 데이터가 표본에 없음 — 원-윈도우 데이터 요청 게시판으로 수요 등록 제안`);
    return { question, topics, region: want, join_unit: commonName, steps, warnings,
      final: `${commonName} 단위 표로 결합 → 역할별 지표를 표준화(0~1) → 지도·순위로 표시` };
  }
  root.OneRecipe = { tag, search, recipe, topicsOf, regionOf };
  if (typeof module !== "undefined") module.exports = root.OneRecipe;
})(typeof globalThis !== "undefined" ? globalThis : this);
