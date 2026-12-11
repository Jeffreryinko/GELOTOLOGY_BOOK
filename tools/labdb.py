"""연구소 데이터베이스(data/lab.json) → 탐험 페이지 생성.

lab.json 은 GELOTOLOGY LAB 의 전체 내보내기(사례·문헌·개념·이론·가설·인물·보고서)에서
내부 운영 기록(control)을 뺀 것입니다. 이 모듈은 build.py 에서 불러 씁니다.
"""
import collections, html, json, math, re

import art

TENSION = art.tension_curve()
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAB = json.loads((ROOT / "data/lab.json").read_text(encoding="utf-8"))
esc = html.escape

OV = LAB["overview"]
CASES = LAB["cases"]
CASE = {c["case_id"]: c for c in CASES}
DET = LAB["case_details"]
SOURCES = LAB["library"]["sources"]
SRC = {s["source_id"]: s for s in SOURCES}
CONCEPTS = LAB["library"]["concepts"]
THEORIES = LAB["patterns"]["theories"]
PATTERNS = LAB["patterns"]["patterns"]
COUNTERS = LAB["patterns"]["counter_examples"]
HYPS = LAB["hypotheses"]["hypotheses"]
DIVS = {x["division_id"]: x for x in OV["divisions"]}
FIELDS = {x["field_id"]: x for x in OV["fields"]}
PROJECTS = OV["projects"]
ACTORS = LAB["creators"]["actors"]
SLOTS = LAB["creators"]["filled_slots"]
DOCS = LAB["doc_contents"]
GROUPS = LAB["docs_groups"]

# 연구소 DB 에는 유형 문자의 정의 문서가 없어서, 실제로 실린 사례들을 보고 뜻을 붙였습니다.
EPI = {
    "A": ("개별 사건", "날짜·인물·장면까지 추적되는 한 번의 실제 사건"),
    "B": ("연구 보고", "논문·체계적 관찰이 보고한 결과"),
    "C": ("역사 사료", "옛 문헌에 남은 기록"),
    "D": ("작품·매체", "공개된 공연·영상·문학 작품"),
    "E": ("번역·변환 실험", "같은 유머를 다른 언어·형식으로 옮겨 본 기록"),
    "F": ("AI 생성", "AI가 만든 유머에 대한 관찰"),
    "G": ("일반 현상", "특정 사건이 아니라 널리 알려진 현상의 요약"),
}
CORPUS = {
    "A": "작품·공연 사례", "B": "역사 사료", "C": "동물의 웃음", "D": "번역", "E": "실패·경계",
    "F": "사회적 웃음", "G": "발달(영아)", "H": "병리·임상", "I": "영상 실험", "J": "디지털 밈",
    "K": "AI 유머", "L": "번역 실험",
}
SRC_STATUS = {
    "EVIDENCE_EXTRACTED": ("근거 추출", "전문을 읽고 수치·근거를 뽑아 둔 문헌"),
    "FULLTEXT_ACQUIRED": ("전문 확보", "전문은 확보했지만 아직 분석 전"),
    "ABSTRACT_REVIEWED": ("초록 검토", "초록까지 읽은 문헌"),
    "METADATA_VERIFIED": ("서지 확인", "제목·저자·연도만 확인"),
    "DISCOVERED": ("발견", "목록에만 올라 있고 아직 확인 전"),
}
AX_STATUS = {"observed": "관찰", "reported": "보고", "inferred": "추론", "unverified": "미확인",
             "not_applicable": "해당 없음", "disputed": "논쟁"}
LANG = {"ko": "한국어", "en": "영어", "zh": "중국어", "zh-yue": "광둥어", "la": "라틴어", "grc": "고대 그리스어",
        "multi": "다언어", "ja": "일본어", "de": "독일어", "fr": "프랑스어", "es": "스페인어", "ru": "러시아어",
        "it": "이탈리아어", "hi": "힌디어", "ar": "아랍어", "pt": "포르투갈어"}
NATURE = {"historical_record": "기록·작품", "observed_real": "실제 관찰", "direct_experiment": "직접 실험", "ai_generated": "AI 생성"}

STOP = set("""사례 웃음 유머 개별 관찰 사건 장면 기반 통한 위한 대한 에서 으로 이론 효과 실험 연구 분석 비교 인간 현상 구조
the and of in a an with for on vs from to by its at as is""".split())


def md_lazy():
    import markdown
    m = markdown.Markdown(extensions=["extra", "sane_lists"])
    def f(t):
        m.reset()
        return m.convert((t or "").strip())
    return f


md = md_lazy()


# ---------- ID 자동 링크 ----------
ID_RE = re.compile(r"(?<![A-Za-z0-9\-])(COR-[A-L]-\d{3}|THY-\d{3}|PAT-\d{3}|CNT-\d{3}|HY-\d{3}|CON-\d{3}|SRC-[A-Z0-9]+(?:-[A-Z0-9]+)?|DIV-\d{2}|G\d{2}|P\d{2})(?![A-Za-z0-9])")


def href_for(i, up):
    if i.startswith("COR-") and i in CASE:
        return f"{up}cases/{i}.html"
    if i.startswith(("THY-", "PAT-", "CNT-")):
        return f"{up}theories/index.html#{i}"
    if i.startswith("HY-"):
        return f"{up}hypotheses/index.html#{i}"
    if i.startswith("CON-"):
        return f"{up}concepts/index.html#{i}"
    if i.startswith("SRC-") and i in SRC:
        return f"{up}library/index.html#{i}"
    if i.startswith("DIV-") and i in DIVS:
        return f"{up}divisions/index.html#{i}"
    if re.fullmatch(r"G\d{2}", i) and i in FIELDS:
        return f"{up}divisions/index.html#{i}"
    if re.fullmatch(r"P\d{2}", i) and any(p["project_id"] == i for p in PROJECTS):
        return f"{up}divisions/index.html#{i}"
    return None


def linkify(h, up):
    """HTML 의 태그 바깥 텍스트에서 연구소 ID 를 찾아 링크로 바꾼다 (a 태그 안은 건드리지 않음)."""
    out, in_a = [], 0
    for part in re.split(r"(<[^>]+>)", h):
        if part.startswith("<"):
            if re.match(r"<a[\s>]", part):
                in_a += 1
            elif part.startswith("</a"):
                in_a = max(0, in_a - 1)
            out.append(part)
        elif in_a:
            out.append(part)
        else:
            def rep(m):
                u = href_for(m.group(1), up)
                return f'<a class="idl" href="{u}">{m.group(1)}</a>' if u else m.group(1)
            out.append(ID_RE.sub(rep, part))
    return "".join(out)


def mdl(t, up):
    return linkify(md(t), up)


# ---------- 장 ↔ 연구소 데이터 연결 ----------
def tokens(s):
    s = re.sub(r"PMC\d+|N=\d+|\d+", " ", s or "")
    toks = re.findall(r"[A-Za-z][A-Za-z'\-]{3,}|[가-힣]{2,}", s)
    return {t for t in toks if t.lower() not in STOP and t not in STOP}


class Linker:
    def __init__(self, chs):
        self.chs = chs
        self.text = {c["id"]: " ".join([c["title"], c["topic"], c["lede"], c["orig"], c["read"], c["keys"]]) for c in chs}
        self.low = {k: v.lower() for k, v in self.text.items()}
        self.df = collections.Counter()
        self._cache = {}

    def _df(self, t):
        if t not in self._cache:
            tl = t.lower()
            self._cache[t] = sum(1 for v in self.low.values() if tl in v)
        return self._cache[t]

    def score(self, cid, toks):
        txt = self.low[cid]
        sc, rare = 0.0, 0
        for t in toks:
            tl = t.lower()
            if tl in txt:
                df = self._df(t)
                if df == 0 or df > 12:
                    continue
                w = math.log(len(self.chs) / df)
                sc += w
                if df <= 4 and len(t) >= 3:
                    rare += 1
        return sc if (rare >= 1 and sc >= 4.5) or sc >= 8 else 0

    def match(self, items, key_fn, id_fn, top=6, per_item_cap=None):
        """반환: {chapter_id: [(score,item_id)...]} 와 {item_id: [chapter_id...]}"""
        ch2, it2 = collections.defaultdict(list), collections.defaultdict(list)
        for it in items:
            toks = key_fn(it)
            scored = []
            for c in self.chs:
                s = self.score(c["id"], toks)
                if s:
                    scored.append((s, c["id"]))
            scored.sort(reverse=True)
            if per_item_cap:
                scored = scored[:per_item_cap]
            for s, cid in scored:
                ch2[cid].append((s, id_fn(it)))
                it2[id_fn(it)].append(cid)
        for cid in ch2:
            ch2[cid] = sorted(ch2[cid], reverse=True)[:top]
        return ch2, it2


def case_tokens(c):
    t = c["title"]
    toks = tokens(t)
    # 괄호 안 원어 이름, 꺾쇠 안 작품명은 통째로도 넣는다
    for m in re.findall(r"\(([^)]{3,40})\)|<([^>]{2,30})>|『([^』]{2,20})』", t):
        for g in m:
            if g and not re.search(r"PMC|N=|\d{4}", g):
                toks.add(g.strip())
    return toks


GENERIC = {"웃음", "유머", "놀이", "유희", "이론", "가설", "모델", "Theory", "Humor", "Laughter", "Play", "Delivery", "Reversal", "Timing",
           "재미", "즐거움", "장난", "희극", "미소", "Smile", "Fun", "Joy", "Game", "Comedy", "반복", "위반", "Status"}


def phrases(name):
    name = re.sub(r"\s*(이론|가설|후보)$", "", name or "")
    name = re.sub(r"\bTheory\b", "", name)
    parts = re.split(r"\s*(?:[/·(),\-]|\bvs\b|&| and |과 |와 |및 )\s*", name)
    out = []
    for x in parts:
        x = x.strip()
        if not x or x in GENERIC:
            continue
        if re.fullmatch(r"[A-Za-z ]+", x) and len(x) < 4:
            if x.isupper() and len(x) >= 3:
                out.append(x)
            continue
        if len(x) >= 2:
            out.append(x)
    return out


def phrase_match(L, items, key_fn, idk, min_count=2, per_item=8, per_ch=4):
    ch2, it2 = collections.defaultdict(list), collections.defaultdict(list)
    for it in items:
        ps = [x for x in key_fn(it) if L._df(x) <= 100]
        if not ps:
            continue
        scored = []
        for c in L.chs:
            txt = L.text[c["id"]]
            n = sum(txt.count(x) for x in ps)
            if n >= min_count:
                scored.append((n, c["id"]))
        scored.sort(reverse=True)
        for n, cid in scored[:per_item]:
            ch2[cid].append((n, it[idk]))
            it2[it[idk]].append(cid)
    for cid in ch2:
        ch2[cid] = sorted(ch2[cid], reverse=True)[:per_ch]
    return ch2, it2


def build_links(chs):
    L = Linker(chs)
    links = {}
    links["cases"] = L.match(CASES, case_tokens, lambda c: c["case_id"], top=6, per_item_cap=4)
    links["theories"] = phrase_match(L, THEORIES, lambda t: phrases(t["name_ko"]) + phrases(t["name_en"]), "theory_id")
    links["patterns"] = phrase_match(L, PATTERNS, lambda p: phrases(p["name_ko"]), "pattern_id")
    links["concepts"] = phrase_match(L, CONCEPTS, lambda c: phrases(c["term_ko"]) + phrases(c["term_en"]), "concept_id", min_count=3)
    # 문헌: 장의 참고 목록에 첫 저자 성 + 연도가 함께 있으면 연결
    ch_src, src_ch = collections.defaultdict(list), collections.defaultdict(list)
    for s in SOURCES:
        if s["source_type"] != "paper" or not s.get("authors") or not s.get("year"):
            continue
        first = re.split(r"[,&;]| and ", s["authors"])[0].strip()
        sur = [w for w in re.findall(r"[A-Za-z][A-Za-z'\-]+", first) if len(w) > 2]
        if not sur or first.startswith("PMC"):
            continue
        sur = sur[-1]
        for c in chs:
            refs = c["refs"]
            if re.search(rf"\b{re.escape(sur)}\b", refs) and str(s["year"]) in refs:
                ch_src[c["id"]].append(s["source_id"])
                src_ch[s["source_id"]].append(c["id"])
    links["sources"] = (ch_src, src_ch)
    # 분과: 시트의 G-코드
    ch_g, g_ch = {}, collections.defaultdict(list)
    for c in chs:
        gs = re.findall(r"G\d{2}", c["links"] or "")
        ch_g[c["id"]] = gs
        for g in gs:
            g_ch[g].append(c["id"])
    links["fields"] = (ch_g, g_ch)
    return links


# ---------- 공통 조각 ----------
def epi_badge(e):
    n, d = EPI.get(e, (e or "?", ""))
    return f'<span class="ep ep-{esc(e or "x")}" title="{esc(d)}">{esc(e or "?")} · {esc(n)}</span>'


def st_badge(s):
    n, d = SRC_STATUS.get(s, (s or "", ""))
    return f'<span class="sst sst-{esc((s or "").lower())}" title="{esc(d)}">{esc(n)}</span>'


def case_card(c, up, chs_by_id=None):
    return (f'<a class="ccard" href="{up}cases/{c["case_id"]}.html" data-epi="{esc(c["epistemic_type"] or "")}" '
            f'data-cor="{esc(c["corpus_type"])}" data-div="{esc(c["primary_division_id"] or "")}">'
            f'<div class="cid">{c["case_id"]} {epi_badge(c["epistemic_type"])}</div>'
            f'<div class="ct">{esc(c["title"])}</div><div class="cs">{esc(c["summary"] or "")}</div></a>')


def ch_link(c, up):
    return f'<a href="{up}ch/{c["id"]}.html">{c["id"]} · {esc(c["title"])}</a>'


def axes_of(cid):
    det = DET.get(cid) or {}
    u = det.get("uhn") or {}
    try:
        return json.loads(u.get("axes_json") or "{}")
    except Exception:
        return {}


UHN_LABELS = ["원본 자료", "행위자 및 수용자", "환경과 사회적 상황", "자극의 유형", "사건 순서", "인지 기제 후보",
              "언어 구조", "시간 구조", "신체와 음향", "인지 요구 능력", "사회 구조", "감정", "표현 및 실제 반응",
              "후속 행동과 효과", "문화 및 번역", "창작 및 계보", "실험과 대조군", "증거와 불확실성"]


def axval(v):
    if isinstance(v, dict):
        return v.get("value"), v.get("status"), v.get("label")
    return v, None, None


# ---------- 페이지 생성 ----------
def build_all(OUT, page, chs, links):
    chs_by_id = {c["id"]: c for c in chs}
    case_ch = links["cases"][1]
    build_cases(OUT, page, chs_by_id, case_ch)
    build_theories(OUT, page, chs_by_id, links)
    build_hypotheses(OUT, page)
    build_concepts(OUT, page, chs_by_id, links)
    build_library(OUT, page, chs_by_id, links)
    build_people(OUT, page)
    build_divisions(OUT, page, chs_by_id, links)
    build_reports(OUT, page)
    build_academy(OUT, page)


def build_cases(OUT, page, chs_by_id, case_ch):
    d = OUT / "cases"
    d.mkdir(exist_ok=True)
    # 역참조: 사례 → 가설/반례/보고서
    hy_by_case = collections.defaultdict(list)
    for h in HYPS:
        for cid in set(re.findall(r"COR-[A-L]-\d{3}", " ".join(str(h.get(k) or "") for k in h))):
            hy_by_case[cid].append(h)
    cnt_by_case = collections.defaultdict(list)
    for x in COUNTERS:
        cnt_by_case[x["case_id"]].append(x)
    doc_by_case = collections.defaultdict(list)
    for path, txt in DOCS.items():
        for cid in set(re.findall(r"COR-[A-L]-\d{3}", txt)):
            doc_by_case[cid].append(path)
    proj_by_case = collections.defaultdict(list)
    for p in PROJECTS:
        for cid in re.findall(r"COR-[A-L]-\d{3}", p.get("linked_cases") or ""):
            proj_by_case[cid].append(p)

    order = [c["case_id"] for c in CASES]
    for i, c in enumerate(CASES):
        cid = c["case_id"]
        det = DET.get(cid) or {}
        st, cx, rs = det.get("stimulus") or {}, det.get("context") or {}, det.get("response") or {}
        ax = axes_of(cid)
        mech = axval(ax.get("U06"))[0]
        guess = ""
        if mech:
            guess = (f'<details class="guess"><summary>먼저 추리해 보기 — 이 장면은 왜 웃길까(혹은 왜 웃음이 났을까)? '
                     f'생각해 본 뒤 눌러 보세요.</summary><p><b>연구소가 적어 둔 기제 후보</b>: {esc(str(mech))}</p></details>')
        rows = []
        for k, lab in [("raw_excerpt", "자극 원문·요약"), ("medium", "매체"), ("language_code", "언어"), ("translation_notes", "번역 메모")]:
            v = st.get(k)
            if v:
                rows.append((lab, LANG.get(v, v) if k == "language_code" else v))
        for k, lab in [("recipient_desc", "받는 사람"), ("environment", "환경"), ("social_relation", "관계"),
                       ("cultural_context", "문화 맥락"), ("era", "시대")]:
            if cx.get(k):
                rows.append((lab, cx[k]))
        lo = {"yes": "예", "no": "아니오", "unverified": "미확인", "partial": "부분적", "reported": "보고됨", "observed": "관찰됨", "inferred": "추론"}
        for k, lab in [("expression_observed", "관찰된 반응"), ("laughter_occurred", "웃음 발생"),
                       ("felt_amusement", "재미 느낌"), ("follow_up_behavior", "이후 행동"), ("evidence_status", "근거 상태")]:
            v = rs.get(k)
            if v:
                rows.append((lab, lo.get(v, v)))
        facts = "".join(f"<dt>{esc(a)}</dt><dd>{esc(str(b))}</dd>" for a, b in rows)
        cells = []
        for n in range(1, 19):
            k = f"U{n:02d}"
            v, s, lab = axval(ax.get(k))
            lab = lab if lab and lab != k else UHN_LABELS[n - 1]
            s = s or "unverified"
            cells.append(f'<div class="ax ax-{esc(s)}"><div class="axk">{k} {esc(lab)}</div>'
                         f'<div class="axv">{esc(str(v)) if v else "—"}</div><div class="axs">{esc(AX_STATUS.get(s, s))}</div></div>')
        uhn = f'<div class="uhn">{"".join(cells)}</div>' if ax else '<p class="sub">이 사례는 아직 18축 해부가 비어 있습니다.</p>'
        s = SRC.get(c["source_id"]) or {}
        src_html = ""
        if s:
            url = s.get("url") or ""
            label = "검색 결과로 이동" if "results?search_query" in url else "원문 열기"
            src_html = (f'<div class="srcbox"><div>{st_badge(s.get("source_status"))} <a class="idl" href="../library/index.html#{s["source_id"]}">{s["source_id"]}</a></div>'
                        f'<div class="ct">{esc(s.get("title") or "")}</div><div class="cs">{esc(s.get("authors") or "")} · {esc(str(s.get("year") or ""))} {esc(s.get("venue") or "")}</div>'
                        + (f'<div class="cs">위치: {esc(c["traceable_locator"])}</div>' if c.get("traceable_locator") else "")
                        + (f'<div><a href="{esc(url)}" rel="noopener" target="_blank">{label} ↗</a></div>' if url else "") + "</div>")
        rel = []
        chs = [chs_by_id[x] for x in case_ch.get(cid, []) if x in chs_by_id]
        if chs:
            rel.append("<h3>이 사례가 나오는 장</h3><ul>" + "".join(f"<li>{ch_link(x, '../')}</li>" for x in chs) + "</ul>")
        if hy_by_case.get(cid):
            rel.append("<h3>이 사례를 근거로 삼는 가설</h3><ul>" + "".join(
                f'<li><a href="../hypotheses/index.html#{h["hypothesis_id"]}">{h["hypothesis_id"]} {esc(h["title"])}</a></li>' for h in hy_by_case[cid]) + "</ul>")
        if cnt_by_case.get(cid):
            rel.append("<h3>이 사례가 반례가 되는 이론</h3><ul>" + "".join(
                f'<li>{linkify(esc(x["description"]), "../")}</li>' for x in cnt_by_case[cid]) + "</ul>")
        if proj_by_case.get(cid):
            rel.append("<h3>이 사례를 쓰는 연구 프로젝트</h3><ul>" + "".join(
                f'<li><a href="../divisions/index.html#{p["project_id"]}">{p["project_id"]} {esc(p["title"])}</a> — 남은 질문: {esc(p.get("open_questions") or "")}</li>' for p in proj_by_case[cid]) + "</ul>")
        if doc_by_case.get(cid):
            rel.append("<h3>이 사례를 언급하는 연구 보고서</h3><ul>" + "".join(
                f'<li><a href="../reports/{doc_slug(p)}.html">{esc(doc_title(p))}</a></li>' for p in doc_by_case[cid][:8]) + "</ul>")
        dv = DIVS.get(c.get("primary_division_id") or "")
        pv = order[i - 1] if i else None
        nx = order[i + 1] if i + 1 < len(order) else None
        pager = '<nav class="pager">' + (f'<a href="{pv}.html"><small>이전 사례</small>{esc(CASE[pv]["title"][:40])}</a>' if pv else "<span></span>") + \
                (f'<a class="next" href="{nx}.html"><small>다음 사례</small>{esc(CASE[nx]["title"][:40])}</a>' if nx else "<span></span>") + "</nav>"
        body = f"""<div class="chap-head" style="padding:0 20px"><div class="kicker"><a href="index.html">사례 해부실</a> · {cid} · {esc(CORPUS.get(c['corpus_type'], c['corpus_type']))}</div>
<h1>{esc(c['title'])}</h1><p class="lede">{esc(c['summary'] or '')}</p>
<div class="tags">{epi_badge(c['epistemic_type'])} <span class="badge">{esc(NATURE.get(c.get('record_nature'), c.get('record_nature') or ''))}</span> <span class="badge">등급 {esc(c.get('tier') or '')}</span>
{f'<a class="badge" href="../divisions/index.html#{dv["division_id"]}">{esc(dv["name_ko"])}</a>' if dv else ''}</div></div>
<div class="dbwrap"><figure class="figbox">{TENSION}<figcaption>웃음의 일반적인 긴장 곡선. 아래 기록과 18축 해부는 이 곡선의 각 지점을 쪼개 본 것이다.</figcaption></figure>{guess}
<h2>장면 기록</h2><dl class="facts">{facts}</dl>
<h2>18축 해부 <small class="sub">UHN · 웃음을 18개 측면으로 쪼개 적은 표</small></h2>
<p class="sub">칸의 색은 그 내용이 어떻게 얻어졌는지를 뜻합니다: <span class="ax-chip ax-observed">관찰</span> <span class="ax-chip ax-reported">보고</span> <span class="ax-chip ax-inferred">추론</span> <span class="ax-chip ax-unverified">미확인</span></p>
{uhn}<h2>출처</h2>{src_html or '<p class="sub">연결된 출처 없음</p>'}
{''.join(rel)}</div>{pager}"""
        (d / f"{cid}.html").write_text(page(f"{c['title']} — 사례 해부실", body, 1, desc=c["summary"] or c["title"]), encoding="utf-8")

    # 목록
    cnt_e = collections.Counter(c["epistemic_type"] for c in CASES)
    cnt_c = collections.Counter(c["corpus_type"] for c in CASES)
    cnt_d = collections.Counter(c["primary_division_id"] for c in CASES)
    def chips(name, items):
        return f'<div class="chips" data-k="{name}"><button class="chip on" data-v="">전체</button>' + "".join(
            f'<button class="chip" data-v="{esc(k)}">{esc(lab)} <small>{n}</small></button>' for k, lab, n in items) + "</div>"
    fe = chips("epi", [(k, f"{k} {EPI[k][0]}", cnt_e[k]) for k in sorted(cnt_e) if k in EPI])
    fc = chips("cor", [(k, CORPUS.get(k, k), cnt_c[k]) for k in sorted(cnt_c)])
    fd = chips("div", [(k, DIVS[k]["name_ko"], cnt_d[k]) for k in sorted(cnt_d) if k in DIVS])
    legend = "".join(f"<li>{epi_badge(k)} {esc(v[1])}</li>" for k, v in EPI.items())
    body = f"""<section class="section"><div class="wrap"><div class="kicker-s">연구소 데이터</div><h2>사례 해부실</h2>
<p class="sub">연구소가 모은 실제 웃음 사례 {len(CASES)}건. 각 사례는 장면 기록, 18축 해부, 출처로 이루어져 있습니다. 사례를 열면 먼저 '왜 웃긴가'를 추리해 볼 수 있습니다.</p>
<input class="filter" id="q" placeholder="제목·내용으로 찾기 (예: 채플린, 간지럼, 판소리)">
<div class="flabel">근거 유형</div>{fe}<div class="flabel">사례 종류</div>{fc}<div class="flabel">연구 분과</div>{fd}
<p class="sub" id="cnt"></p><div class="cgrid" id="list">{''.join(case_card(c, '../') for c in CASES)}</div>
<details class="legend"><summary>근거 유형 A~G는 무슨 뜻인가요?</summary><ul>{legend}</ul><p class="sub">연구소 DB에는 이 문자의 정의 문서가 없어서, 실제로 분류된 사례들을 보고 뜻을 붙였습니다.</p></details>
</div></section>{FILTER_JS}"""
    (d / "index.html").write_text(page("사례 해부실 — 웃음학", body, 1), encoding="utf-8")


FILTER_JS = """<script>(function(){var f={epi:'',cor:'',div:''},q=document.getElementById('q'),items=[].slice.call(document.querySelectorAll('#list .ccard')),cnt=document.getElementById('cnt');
function run(){var t=(q.value||'').trim().toLowerCase(),n=0;items.forEach(function(e){var ok=(!f.epi||e.dataset.epi===f.epi)&&(!f.cor||e.dataset.cor===f.cor)&&(!f.div||e.dataset.div===f.div)&&(!t||e.textContent.toLowerCase().indexOf(t)>-1);e.style.display=ok?'':'none';if(ok)n++});cnt.textContent=n+'건 보는 중'}
document.querySelectorAll('.chips').forEach(function(g){g.addEventListener('click',function(ev){var b=ev.target.closest('.chip');if(!b)return;g.querySelectorAll('.chip').forEach(function(x){x.classList.remove('on')});b.classList.add('on');f[g.dataset.k]=b.dataset.v;run()})});
q.addEventListener('input',run);run()})();</script>"""

SIMPLE_FILTER = """<script>(function(){var q=document.getElementById('q');if(!q)return;var it=[].slice.call(document.querySelectorAll('.fitem'));q.addEventListener('input',function(){var t=q.value.trim().toLowerCase();it.forEach(function(e){e.style.display=!t||e.textContent.toLowerCase().indexOf(t)>-1?'':'none'})});})();</script>"""


def chapters_line(ids, chs_by_id, up="../"):
    xs = [chs_by_id[i] for i in ids if i in chs_by_id]
    if not xs:
        return ""
    return '<div class="rel">이 책에서: ' + " · ".join(f'<a href="{up}ch/{c["id"]}.html">{c["id"]} {esc(c["title"])}</a>' for c in xs[:8]) + "</div>"


def build_theories(OUT, page, chs_by_id, links):
    d = OUT / "theories"
    d.mkdir(exist_ok=True)
    th_ch, pa_ch = links["theories"][1], links["patterns"][1]
    cnt_by = collections.defaultdict(list)
    for x in COUNTERS:
        cnt_by[x["target_id"]].append(x)
    th = []
    for t in THEORIES:
        cx = "".join(f'<div class="cnt" id="{x["counter_id"]}"><b>반례 {x["counter_id"]}</b> {linkify(esc(x["description"]), "../")} '
                     f'<span class="badge">{esc(x.get("classification") or "")}</span></div>' for x in cnt_by.get(t["theory_id"], []))
        th.append(f'<article class="entry fitem" id="{t["theory_id"]}"><div class="cid">{t["theory_id"]}</div><h3>{esc(t["name_ko"])} <small>{esc(t["name_en"])}</small></h3>'
                  f'<div class="who">제안·대표: {esc(t.get("proponents") or "")}</div><p>{esc(t["core_claim"] or "")}</p>'
                  f'<p class="lim"><b>설명하지 못하는 것</b> {esc(t.get("known_limits") or "")}</p>{cx}{chapters_line(th_ch.get(t["theory_id"], []), chs_by_id)}</article>')
    layer = {"cognitive_mechanism": "인지 기제", "linguistic_device": "언어 장치", "performance_technique": "연행 기술",
             "social_function": "사회적 기능", "structural": "구조", "delivery": "전달"}
    pa = []
    for p in PATTERNS:
        try:
            cond = json.loads(p.get("conditions_json") or "{}")
        except Exception:
            cond = {}
        req = "".join(f"<li>{esc(x)}</li>" for x in cond.get("required", []))
        opt = "".join(f"<li>{esc(x)}</li>" for x in cond.get("optional", []))
        pa.append(f'<article class="entry fitem" id="{p["pattern_id"]}"><div class="cid">{p["pattern_id"]} <span class="badge">{esc(layer.get(p.get("layer"), p.get("layer") or ""))}</span></div>'
                  f'<h3>{esc(p["name_ko"])}</h3><p>{esc(p.get("definition") or "")}</p>'
                  + (f'<div class="cond"><div><b>꼭 있어야 하는 것</b><ul>{req}</ul></div>' + (f'<div><b>있으면 좋은 것</b><ul>{opt}</ul></div>' if opt else "") + "</div>" if req else "")
                  + f'{chapters_line(pa_ch.get(p["pattern_id"], []), chs_by_id)}</article>')
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>이론과 기술</h2>
<p class="sub">웃음을 설명하려는 이론 {len(THEORIES)}개, 웃음을 만드는 기술(패턴) {len(PATTERNS)}개, 그리고 이론을 흔드는 반례 {len(COUNTERS)}건. 각 이론에는 '설명하지 못하는 것'을 함께 적었습니다.</p>
<input class="filter" id="q" placeholder="이론·기술 찾기 (예: 우월, 3의 법칙, Bergson)">
<div class="jump"><a href="#theories">이론 {len(THEORIES)}</a><a href="#patterns">웃음의 기술 {len(PATTERNS)}</a></div>
<h2 id="theories" class="sec">이론</h2>{''.join(th)}<h2 id="patterns" class="sec">웃음의 기술</h2>{''.join(pa)}</div></section>{SIMPLE_FILTER}"""
    (d / "index.html").write_text(page("이론과 기술 — 웃음학", body, 1), encoding="utf-8")


def build_hypotheses(OUT, page):
    d = OUT / "hypotheses"
    d.mkdir(exist_ok=True)
    stl = {"idea": "착상", "revised": "수정됨", "refined": "다듬음", "supported": "지지됨"}
    items = []
    for h in HYPS:
        rows = [("왜 그렇게 생각하나", h.get("rationale")), ("무엇이 나오면 틀린 것인가", h.get("falsification_conditions")),
                ("바꿔 볼 것 (독립변수)", h.get("iv")), ("잴 것 (종속변수)", h.get("dv")), ("고정할 것 (통제)", h.get("controls")),
                ("재는 방법", h.get("measurement_method")), ("지금까지의 근거", h.get("evidence_notes")), ("걸리는 점", h.get("counter_examples"))]
        dl = "".join(f"<dt>{esc(a)}</dt><dd>{linkify(esc(b), '../')}</dd>" for a, b in rows if b)
        items.append(f'<article class="entry fitem" id="{h["hypothesis_id"]}"><div class="cid">{h["hypothesis_id"]} <span class="badge hs-{esc(h.get("status") or "")}">{esc(stl.get(h.get("status"), h.get("status") or ""))}</span></div>'
                     f'<h3>{esc(h["title"])}</h3><p class="stmt">{esc(h["statement"])}</p><dl class="facts">{dl}</dl></article>')
    cnt = collections.Counter(h.get("status") for h in HYPS)
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>가설 실험실</h2>
<p class="sub">연구소가 세운 가설 {len(HYPS)}개. 좋은 가설은 '무엇이 나오면 내가 틀린 것인지'를 먼저 말해 둡니다. 현재 상태: {' · '.join(f'{stl.get(k,k)} {v}' for k,v in cnt.items())}. 대부분은 아직 착상 단계이며, 검증된 결론으로 읽으면 안 됩니다.</p>
<input class="filter" id="q" placeholder="가설 찾기">{''.join(items)}</div></section>{SIMPLE_FILTER}"""
    (d / "index.html").write_text(page("가설 실험실 — 웃음학", body, 1), encoding="utf-8")


def build_concepts(OUT, page, chs_by_id, links):
    d = OUT / "concepts"
    d.mkdir(exist_ok=True)
    co_ch = links["concepts"][1]
    lens = [("lexical_def", "사전"), ("etymology", "어원"), ("philosophical_def", "철학"), ("psychological_def", "심리학"),
            ("biological_def", "생물학"), ("sociological_def", "사회학"), ("linguistic_def", "언어학"), ("operational_def", "측정 정의")]
    items = []
    for c in CONCEPTS:
        tabs = "".join(f'<div class="lens"><b>{lab}</b><span>{esc(c.get(k) or "")}</span></div>' for k, lab in lens if c.get(k))
        items.append(f'<article class="entry fitem" id="{c["concept_id"]}"><div class="cid">{c["concept_id"]}</div><h3>{esc(c["term_ko"])} <small>{esc(c["term_en"])}</small></h3>'
                     f'<div class="lenses">{tabs}</div>'
                     + (f'<p class="lim"><b>기존 정의의 한계</b> {esc(c["existing_limits"])}</p>' if c.get("existing_limits") else "")
                     + (f'<p class="cand"><b>연구소의 후보 정의</b> {esc(c["candidate_def"])}</p>' if c.get("candidate_def") else "")
                     + f'{chapters_line(co_ch.get(c["concept_id"], []), chs_by_id)}</article>')
    nav = "".join(f'<a href="#{c["concept_id"]}">{esc(c["term_ko"])}</a>' for c in CONCEPTS)
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>개념 사전</h2>
<p class="sub">웃음, 유머, 놀이, 재미… 같은 낱말도 학문마다 다르게 정의합니다. {len(CONCEPTS)}개 핵심 개념을 여덟 개의 렌즈로 나란히 놓았습니다.</p>
<div class="jump">{nav}</div><input class="filter" id="q" placeholder="개념 찾기">{''.join(items)}</div></section>{SIMPLE_FILTER}"""
    (d / "index.html").write_text(page("개념 사전 — 웃음학", body, 1), encoding="utf-8")


def build_library(OUT, page, chs_by_id, links):
    d = OUT / "library"
    d.mkdir(exist_ok=True)
    src_ch = links["sources"][1]
    cases_by_src = collections.defaultdict(list)
    for c in CASES:
        cases_by_src[c["source_id"]].append(c)
    tl = {"paper": "논문", "video": "영상", "historical": "사료", "observation": "관찰"}
    items = []
    for s in sorted(SOURCES, key=lambda s: (list(SRC_STATUS).index(s.get("source_status")) if s.get("source_status") in SRC_STATUS else 9, s["source_id"])):
        url = s.get("url") or ""
        doi = s.get("doi") or ""
        lk = []
        if doi:
            lk.append(f'<a href="https://doi.org/{esc(doi)}" target="_blank" rel="noopener">DOI ↗</a>')
        if url:
            lk.append(f'<a href="{esc(url)}" target="_blank" rel="noopener">{"검색 ↗" if "search_query" in url else "원문 ↗"}</a>')
        cs = cases_by_src.get(s["source_id"], [])
        items.append(f'<article class="src fitem" id="{s["source_id"]}" data-st="{esc(s.get("source_status") or "")}" data-ty="{esc(s.get("source_type") or "")}">'
                     f'<div class="cid">{s["source_id"]} {st_badge(s.get("source_status"))} <span class="badge">{esc(tl.get(s.get("source_type"), s.get("source_type") or ""))}</span></div>'
                     f'<div class="ct">{esc(s.get("title") or "")}</div><div class="cs">{esc(s.get("authors") or "")} · {esc(str(s.get("year") or ""))} · {esc(s.get("venue") or "")}</div>'
                     + (f'<div class="cs">{esc(s["notes"])}</div>' if s.get("notes") else "")
                     + (f'<div class="links">{" ".join(lk)}</div>' if lk else "")
                     + ("<div class=\"rel\">사례: " + " · ".join(f'<a href="../cases/{c["case_id"]}.html">{c["case_id"]}</a>' for c in cs) + "</div>" if cs else "")
                     + chapters_line(src_ch.get(s["source_id"], []), chs_by_id) + "</article>")
    cs = collections.Counter(s.get("source_status") for s in SOURCES)
    ct = collections.Counter(s.get("source_type") for s in SOURCES)
    stc = '<div class="chips" data-k="st"><button class="chip on" data-v="">전체</button>' + "".join(
        f'<button class="chip" data-v="{k}">{SRC_STATUS[k][0]} <small>{cs[k]}</small></button>' for k in SRC_STATUS if cs[k]) + "</div>"
    tyc = '<div class="chips" data-k="ty"><button class="chip on" data-v="">전체</button>' + "".join(
        f'<button class="chip" data-v="{k}">{tl.get(k,k)} <small>{v}</small></button>' for k, v in ct.items()) + "</div>"
    legend = "".join(f"<li>{st_badge(k)} {esc(v[1])}</li>" for k, v in SRC_STATUS.items())
    js = """<script>(function(){var f={st:'',ty:''},q=document.getElementById('q'),it=[].slice.call(document.querySelectorAll('.src')),cnt=document.getElementById('cnt');
function run(){var t=q.value.trim().toLowerCase(),n=0;it.forEach(function(e){var ok=(!f.st||e.dataset.st===f.st)&&(!f.ty||e.dataset.ty===f.ty)&&(!t||e.textContent.toLowerCase().indexOf(t)>-1);e.style.display=ok?'':'none';if(ok)n++});cnt.textContent=n+'건'}
document.querySelectorAll('.chips').forEach(function(g){g.addEventListener('click',function(ev){var b=ev.target.closest('.chip');if(!b)return;g.querySelectorAll('.chip').forEach(function(x){x.classList.remove('on')});b.classList.add('on');f[g.dataset.k]=b.dataset.v;run()})});q.addEventListener('input',run);run();
if(location.hash){var e=document.getElementById(location.hash.slice(1));if(e){e.classList.add('hl');e.scrollIntoView()}}})();</script>"""
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>문헌함</h2>
<p class="sub">연구소가 모은 자료 {len(SOURCES)}건. 얼마나 깊이 읽었는지에 따라 다섯 단계로 표시했습니다. '발견'·'서지 확인' 단계 자료는 내용을 아직 검증하지 않은 것입니다.</p>
<ul class="legend-inline">{legend}</ul>
<input class="filter" id="q" placeholder="제목·저자로 찾기 (예: Provine, Panksepp, 판소리)"><div class="flabel">읽은 깊이</div>{stc}<div class="flabel">종류</div>{tyc}
<p class="sub" id="cnt"></p>{''.join(items)}</div></section>{js}"""
    (d / "index.html").write_text(page("문헌함 — 웃음학", body, 1), encoding="utf-8")


def build_people(OUT, page):
    d = OUT / "people"
    d.mkdir(exist_ok=True)
    langs = []
    for x in LAB["creators"]["lang_summary"]:
        langs.append((x["language_code"], x["language_name"]))
    decades = sorted({s["decade"] for s in SLOTS})
    grid = collections.defaultdict(list)
    for s in SLOTS:
        grid[(s["language_code"], s["decade"])].append(s)
    head = "<tr><th></th>" + "".join(f"<th>{esc(dc[:4])}</th>" for dc in decades) + "</tr>"
    trs = []
    for lc, ln in langs:
        tds = []
        for dc in decades:
            ss = grid.get((lc, dc), [])
            names = "".join(f'<li>{esc(s["actor_name"] or "")}<small>{esc(s.get("creator_role") or "")}</small></li>' for s in ss)
            tds.append(f'<td><details><summary>{len(ss)}</summary><ul>{names}</ul></details></td>')
        trs.append(f"<tr><th>{esc(ln)}</th>{''.join(tds)}</tr>")
    # 슬롯이 아닌 특수 행위자 (동물·AI·고대 등)
    slot_ids = {s["actor_id"] for s in SLOTS}
    extra = [a for a in ACTORS if a["actor_id"] not in slot_ids]
    tl = {"human_creator": "사람", "animal_species": "동물", "human_audience": "관객", "ai_system": "AI"}
    ex = "".join(f'<div class="src fitem"><div class="cid">{a["actor_id"]} <span class="badge">{esc(tl.get(a["actor_type"], a["actor_type"]))}</span></div>'
                 f'<div class="ct">{esc(a["name"])}</div><div class="cs">{esc(a.get("region") or "")} · {esc(a.get("era_decade") or "")} · {esc(a.get("notes") or "")}</div></div>' for a in extra)
    lists = []
    for lc, ln in langs:
        ss = sorted([s for s in SLOTS if s["language_code"] == lc], key=lambda s: s["slot_id"])
        lists.append(f'<details class="langlist fitem"><summary>{esc(ln)} · {len(ss)}명</summary><ul class="plist">' + "".join(
            f'<li><span class="dc">{esc(s["decade"])}</span> {esc(s["actor_name"] or "")} <small>{esc(s.get("creator_role") or "")}</small></li>' for s in ss) + "</ul></details>")
    body = f"""<section class="section"><div class="wrap"><div class="kicker-s">연구소 데이터</div><h2>인류를 웃긴 사람들 — 세계 지도</h2>
<p class="sub">10개 언어권 × 1900년대부터 2020년대까지 13개 십 년, 칸마다 5명씩 모두 {len(SLOTS)}명의 웃음 창작자. 숫자를 누르면 이름이 펼쳐집니다.
연구소 기록상 상태는 대부분 '조사 중(IN_PROGRESS)'이라 인물 선정과 역할 표기는 확정본이 아닙니다.</p>
<div class="scroll"><table class="pgrid">{head}{''.join(trs)}</table></div>
<h2 class="sec">언어별 명단</h2><input class="filter" id="q" placeholder="이름 찾기 (예: 채플린, 이주일, Loriot)">{''.join(lists)}
<h2 class="sec">시대표 밖의 웃음 행위자</h2><p class="sub">고대 웅변가, 동물 종, AI처럼 십 년 표에 들어가지 않는 행위자 {len(extra)}건.</p><div class="cgrid">{ex}</div>
</div></section>{SIMPLE_FILTER}"""
    (d / "index.html").write_text(page("인류를 웃긴 사람들 — 웃음학", body, 1), encoding="utf-8")


def doc_slug(path):
    keys = sorted(DOCS)
    return f"r{keys.index(path) + 1:03d}"


def doc_title(path):
    txt = DOCS.get(path, "")
    m = re.search(r"^#\s+(.+)$", txt, re.M)
    if m:
        return re.sub(r"[*`]", "", m.group(1)).strip()
    return Path(path).stem.replace("_", " ")


def build_divisions(OUT, page, chs_by_id, links):
    d = OUT / "divisions"
    d.mkdir(exist_ok=True)
    g_ch = links["fields"][1]
    case_by_div = collections.Counter(c["primary_division_id"] for c in CASES)
    rep_by_g = {}
    for p in DOCS:
        m = re.search(r"/(G\d{2})_", p)
        if m:
            rep_by_g[m.group(1)] = p
    blocks = []
    for did, dv in DIVS.items():
        fs = [f for f in FIELDS.values() if f["division_id"] == did]
        fl = []
        for f in fs:
            chs = g_ch.get(f["field_id"], [])
            rp = rep_by_g.get(f["field_id"])
            fl.append(f'<div class="field" id="{f["field_id"]}"><div class="cid">{f["field_id"]}</div><h4>{esc(f["name_ko"])} <small>{esc(f["name_en"])}</small></h4>'
                      f'<p class="q">“{esc(f.get("core_question") or "")}”</p>'
                      + (f'<div class="rel"><a href="../reports/{doc_slug(rp)}.html">분과 연구서 읽기</a></div>' if rp else "")
                      + (f'<div class="rel">이 책에서 {len(chs)}장: ' + " · ".join(f'<a href="../ch/{x}.html">{x}</a>' for x in chs[:12]) + (" …" if len(chs) > 12 else "") + "</div>" if chs else "")
                      + "</div>")
        blocks.append(f'<section class="div" id="{did}"><div class="cid">{did}</div><h3>{esc(dv["name_ko"])} <small>{esc(dv["name_en"])}</small></h3>'
                      f'<p>{esc(dv.get("description") or "")}</p><div class="rel"><a href="../cases/index.html">사례 {case_by_div.get(did, 0)}건</a></div>'
                      f'<div class="fields">{"".join(fl)}</div></section>')
    pj = "".join(f'<article class="entry" id="{p["project_id"]}"><div class="cid">{p["project_id"]} <span class="badge">{esc(p.get("status") or "")}</span></div>'
                 f'<h3>{esc(p["title"])}</h3><p>{esc(p.get("objective") or "")}</p>'
                 + (f'<p class="q">남은 질문 — {esc(p["open_questions"])}</p>' if p.get("open_questions") else "")
                 + f'<div class="rel">{linkify(esc((p.get("linked_hypotheses") or "") + " " + (p.get("linked_cases") or "")), "../")}</div></article>' for p in PROJECTS)
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>학문 지도</h2>
<p class="sub">웃음학을 12개 연구본부와 36개 분과로 나눈 설계도. 분과마다 한 줄짜리 핵심 질문이 있고, 이 책의 어느 장이 그 질문을 다루는지 연결했습니다.</p>
<div class="jump">{''.join(f'<a href="#{k}">{esc(v["name_ko"])}</a>' for k, v in DIVS.items())}<a href="#projects">연구 프로젝트</a></div>
{''.join(blocks)}<h2 id="projects" class="sec">진행 중인 연구 프로젝트 {len(PROJECTS)}</h2>{pj}</div></section>"""
    (d / "index.html").write_text(page("학문 지도 — 웃음학", body, 1), encoding="utf-8")


def build_reports(OUT, page):
    d = OUT / "reports"
    d.mkdir(exist_ok=True)
    groups = []
    for g in GROUPS:
        lis = []
        for f in g["files"]:
            p = f["rel_path"]
            if p not in DOCS:
                continue
            lis.append(f'<li class="fitem"><a href="{doc_slug(p)}.html">{esc(doc_title(p))}</a><small>{esc(p.split("/")[-2] if "/" in p else "")}</small></li>')
        groups.append(f'<h3 class="sec">{esc(g["category"])} <small>{len(lis)}</small></h3><ul class="replist">{"".join(lis)}</ul>')
    for p, txt in DOCS.items():
        body = f"""<div class="chap-head" style="padding:0 20px"><div class="kicker"><a href="index.html">연구 보고서</a> · {esc(p.split('/')[0])}</div></div>
<div class="prose report">{mdl(txt, '../')}</div><p class="sub" style="text-align:center;margin:30px 0 60px">원본 경로: {esc(p)} · 연구소 기록을 그대로 옮겼습니다.</p>"""
        (d / f"{doc_slug(p)}.html").write_text(page(f"{doc_title(p)} — 연구 보고서", body, 1), encoding="utf-8")
    body = f"""<section class="section"><div class="wrap narrow"><div class="kicker-s">연구소 데이터</div><h2>연구 보고서</h2>
<p class="sub">연구소가 남긴 보고서 {len(DOCS)}편 — 논문 정밀 분석, 36분과 연구서, 실험 계획과 재현 분석, 교재. 본문 속 사례·이론·가설 번호는 눌러서 바로 따라갈 수 있습니다.
연구 과정의 기록이므로 이 책 본문보다 거칠고, 일부 수치·서지는 이 사이트에서 다시 확인하지 않았습니다.</p>
<input class="filter" id="q" placeholder="보고서 제목 찾기">{''.join(groups)}</div></section>{SIMPLE_FILTER}"""
    (d / "index.html").write_text(page("연구 보고서 — 웃음학", body, 1), encoding="utf-8")


def build_academy(OUT, page):
    d = OUT / "academy"
    d.mkdir(exist_ok=True)
    items = LAB["academy"]["curricula"] + LAB["academy"]["exams"]
    lis = []
    for i, x in enumerate(items, 1):
        name = x["name"].replace(".md", "").replace("_", " ")
        (d / f"a{i:02d}.html").write_text(page(f"{name} — 웃음학 학습실", f'<div class="chap-head" style="padding:0 20px"><div class="kicker"><a href="index.html">학습실</a></div></div><div class="prose report">{mdl(x["content"], "../")}</div><div style="height:60px"></div>', 1), encoding="utf-8")
        kind = "구술시험" if "시험" in name else "교재"
        lis.append(f'<a class="vol" href="a{i:02d}.html"><div class="no">{kind}</div><h3>{esc(name)}</h3><div class="meta">{len(x["content"]):,}자</div></a>')
    body = f"""<section class="section"><div class="wrap"><div class="kicker-s">연구소 데이터</div><h2>학습실</h2>
<p class="sub">연구소의 하루 단위 교재와 구술시험. 시험 문제는 정답을 싣지 않았습니다 — 먼저 스스로 답해 보고, 책의 해당 장과 사례를 열어 확인하는 방식으로 쓰세요.</p>
<div class="grid">{''.join(lis)}</div></div></section>"""
    (d / "index.html").write_text(page("학습실 — 웃음학", body, 1), encoding="utf-8")


def search_index(chs):
    idx = []
    for c in chs:
        idx.append(["장", c["title"], c["lede"] or c["topic"], f"ch/{c['id']}.html", c["id"]])
    for c in CASES:
        idx.append(["사례", c["title"], c["summary"] or "", f"cases/{c['case_id']}.html", c["case_id"]])
    for t in THEORIES:
        idx.append(["이론", f"{t['name_ko']} {t['name_en']}", t["core_claim"] or "", f"theories/index.html#{t['theory_id']}", t["theory_id"]])
    for p in PATTERNS:
        idx.append(["기술", p["name_ko"], p.get("definition") or "", f"theories/index.html#{p['pattern_id']}", p["pattern_id"]])
    for c in CONCEPTS:
        idx.append(["개념", f"{c['term_ko']} {c['term_en']}", c.get("lexical_def") or "", f"concepts/index.html#{c['concept_id']}", c["concept_id"]])
    for h in HYPS:
        idx.append(["가설", h["title"], h["statement"], f"hypotheses/index.html#{h['hypothesis_id']}", h["hypothesis_id"]])
    for s in SOURCES:
        idx.append(["문헌", s.get("title") or "", f"{s.get('authors') or ''} {s.get('year') or ''}", f"library/index.html#{s['source_id']}", s["source_id"]])
    for f in FIELDS.values():
        idx.append(["분과", f"{f['name_ko']} {f['name_en']}", f.get("core_question") or "", f"divisions/index.html#{f['field_id']}", f["field_id"]])
    for s in SLOTS:
        idx.append(["인물", s["actor_name"] or "", f"{s['language_name']} · {s['decade']} · {s.get('creator_role') or ''}", "people/index.html", s["slot_id"]])
    for p in DOCS:
        idx.append(["보고서", doc_title(p), p, f"reports/{doc_slug(p)}.html", ""])
    return idx


def deep_section(c, links, chs_by_id, up="../"):
    """장 페이지의 '🔬 깊게' 탭 내용."""
    cid = c["id"]
    out = []
    gs = links["fields"][0].get(cid, [])
    if gs:
        fl = "".join(f'<li><a href="{up}divisions/index.html#{g}"><b>{g} {esc(FIELDS[g]["name_ko"])}</b></a> — {esc(FIELDS[g].get("core_question") or "")}</li>' for g in gs if g in FIELDS)
        out.append(f'<h3>이 장이 기대는 연구 분과</h3><ul class="deepl">{fl}</ul>')
    cs = [CASE[i] for _, i in links["cases"][0].get(cid, [])]
    if cs:
        out.append('<h3>함께 볼 실제 사례</h3><p class="sub">본문에 나온 인물·작품·현상과 겹치는 연구소 사례입니다. 열어서 18축 해부를 보세요.</p><div class="cgrid">' + "".join(case_card(x, up) for x in cs) + "</div>")
    if len(cs) < 3:
        divs = [FIELDS[g]["division_id"] for g in gs if g in FIELDS]
        have = {x["case_id"] for x in cs}
        pool = [x for x in CASES if x["primary_division_id"] in divs and x["case_id"] not in have and x["epistemic_type"] in ("A", "B", "C")]
        if pool:
            h = sum(map(ord, cid))
            pick = [pool[(h + k * 7) % len(pool)] for k in range(min(4, len(pool)))]
            pick = list({x["case_id"]: x for x in pick}.values())
            out.append('<h3>같은 분과의 사례</h3><p class="sub">이 장과 직접 겹치지는 않지만, 같은 연구 분과에서 해부한 사례입니다.</p><div class="cgrid">'
                       + "".join(case_card(x, up) for x in pick) + "</div>")
    th = [x for x in THEORIES if x["theory_id"] in {i for _, i in links["theories"][0].get(cid, [])}]
    pa = [x for x in PATTERNS if x["pattern_id"] in {i for _, i in links["patterns"][0].get(cid, [])}]
    if th or pa:
        li = "".join(f'<li><a href="{up}theories/index.html#{t["theory_id"]}"><b>{esc(t["name_ko"])}</b></a> — {esc(t["core_claim"] or "")}<br><small>한계: {esc(t.get("known_limits") or "")}</small></li>' for t in th)
        li += "".join(f'<li><a href="{up}theories/index.html#{p["pattern_id"]}"><b>{esc(p["name_ko"])}</b></a> — {esc(p.get("definition") or "")}</li>' for p in pa)
        out.append(f'<h3>관련 이론과 기술</h3><ul class="deepl">{li}</ul>')
    co = [x for x in CONCEPTS if x["concept_id"] in {i for _, i in links["concepts"][0].get(cid, [])}]
    if co:
        li = "".join(f'<li><a href="{up}concepts/index.html#{x["concept_id"]}"><b>{esc(x["term_ko"])}</b> {esc(x["term_en"])}</a> — {esc(x.get("operational_def") or x.get("lexical_def") or "")}</li>' for x in co)
        out.append(f'<h3>개념 사전에서</h3><ul class="deepl">{li}</ul>')
    case_ids = {x["case_id"] for x in cs}
    hy = [h for h in HYPS if case_ids & set(re.findall(r"COR-[A-L]-\d{3}", " ".join(str(v or "") for v in h.values())))]
    if hy:
        li = "".join(f'<li><a href="{up}hypotheses/index.html#{h["hypothesis_id"]}"><b>{h["hypothesis_id"]} {esc(h["title"])}</b></a><br>{esc(h["statement"])}<br><small>반증 조건: {esc(h.get("falsification_conditions") or "")}</small></li>' for h in hy[:4])
        out.append(f'<h3>열려 있는 가설</h3><p class="sub">이 장의 사례를 근거로 연구소가 세운 가설입니다. 아직 검증되지 않았습니다.</p><ul class="deepl">{li}</ul>')
    ss = [SRC[i] for i in links["sources"][0].get(cid, []) if i in SRC]
    if ss:
        li = "".join(f'<li>{st_badge(s.get("source_status"))} <a href="{up}library/index.html#{s["source_id"]}">{esc(s.get("title") or "")}</a> <small>{esc(s.get("authors") or "")} {s.get("year") or ""}</small></li>' for s in ss)
        out.append(f'<h3>이 장의 참고문헌 중 연구소 문헌함에 있는 것</h3><ul class="deepl">{li}</ul>')
    if not out:
        return '<div class="prose"><p class="note">이 장과 자동으로 이어지는 연구소 자료를 찾지 못했습니다. <a href="../search.html">통합 검색</a>에서 직접 찾아보세요.</p></div>'
    return '<div class="deep">' + "".join(out) + "</div>"
