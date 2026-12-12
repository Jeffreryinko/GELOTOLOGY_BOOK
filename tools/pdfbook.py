"""웃음학 전체를 한 권의 PDF로 (WeasyPrint).

python tools/pdfbook.py  →  assets/gelotology-book.pdf
각주: 본문 속 위첨자 번호 → 쪽 아래 각주(전체 서지) → 장 끝 참고 문헌, 모두 서로 클릭으로 오간다.
내부 링크: 차례, 'N권 M장' 상호 참조, 사례·이론·개념·가설·문헌 번호.
"""
import collections, html, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import labdb  # noqa: E402
import langs as langmod  # noqa: E402
import art  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://jeffreryinko.github.io/GELOTOLOGY_BOOK/"
esc = html.escape
md = build.md

CHS = build.load_chapters()
CH_BY = {c["id"]: c for c in CHS}
VOL = build.VOLMETA
LANGS = langmod.LANGS if hasattr(langmod, "LANGS") else langmod.load()

ANCHORS = set()


def aid(x):
    ANCHORS.add(x)
    return x


# ---------- 내부 링크 ----------
def id_target(i):
    if i.startswith("COR-") and i in labdb.CASE:
        return "case-" + i
    if i.startswith(("THY-", "PAT-", "CNT-", "HY-", "CON-")):
        return i
    if i.startswith("SRC-") and i in labdb.SRC:
        return i
    if re.fullmatch(r"(DIV-\d{2}|G\d{2}|P\d{2})", i):
        return i
    return None


def link_html(h):
    """태그 밖 텍스트에서 연구소 ID와 'N권 M장'을 내부 링크로. 사이트 상대 링크는 절대 주소로."""
    h = re.sub(r'href="(?:\.\./)+', f'href="{SITE}', h)
    h = re.sub(r'href="(?!https?:|#|mailto:)([^"]+)"', lambda m: f'href="{SITE}{m.group(1)}"', h)
    out, in_a = [], 0
    for part in re.split(r"(<[^>]+>)", h):
        if part.startswith("<"):
            if re.match(r"<a[\s>]", part):
                in_a += 1
            elif part.startswith("</a"):
                in_a = max(0, in_a - 1)
            out.append(part)
            continue
        if in_a:
            out.append(part)
            continue

        def rep_id(m):
            t = id_target(m.group(1))
            return f'<a class="xr" href="#{t}">{m.group(1)}</a>' if t else m.group(1)

        def rep_ch(m):
            v, c = int(m.group(1)), int(m.group(2))
            cid = f"V{v:02d}-C{c:02d}"
            return f'<a class="xr" href="#ch-{cid}">{m.group(0)}</a>' if cid in CH_BY else m.group(0)
        part = labdb.ID_RE.sub(rep_id, part)
        part = re.sub(r"(\d{1,2})권\s?(\d{1,2})장", rep_ch, part)
        out.append(part)
    return "".join(out)


# ---------- 각주 ----------
def ref_items(refs):
    items = []
    for line in (refs or "").splitlines():
        line = line.strip()
        if line.startswith(("- ", "* ")):
            items.append(line[2:].strip())
        elif items and line:
            items[-1] += " " + line
    return items


def inline_md(t):
    h = md(t)
    return re.sub(r"^<p>|</p>$", "", h.strip())


CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]
JCLS = {"ㄱ": "K", "ㄲ": "K", "ㅋ": "K", "ㄴ": "N", "ㄷ": "T", "ㄸ": "T", "ㅌ": "T", "ㄹ": "L", "ㅁ": "M", "ㅂ": "P", "ㅃ": "P", "ㅍ": "P",
        "ㅅ": "S", "ㅆ": "S", "ㅈ": "S", "ㅉ": "S", "ㅊ": "S", "ㅎ": "H", "ㅇ": ""}


def ko_skel(w):
    out = []
    for ch in w:
        o = ord(ch) - 0xAC00
        if not 0 <= o < 11172:
            return ""
        cho, jong = CHO[o // 588], JONG[o % 28]
        c = JCLS.get(cho, "")
        if c and c != "H":
            out.append(c)
        if jong:
            j = JCLS.get(jong[:1], "") if jong != "ㅇ" else "N"
            if j and j != "H":
                out.append(j)
    return "".join(out)


def la_skel(w):
    w = w.lower()
    for a, b in [("sch", "S"), ("ph", "p"), ("th", "t"), ("ch", "K"), ("sh", "S"), ("ck", "k"), ("qu", "k"), ("x", "ks"), ("ng", "n")]:
        w = w.replace(a, b)
    w = re.sub(r"c(?=[eiy])", "s", w).replace("c", "k")
    out = []
    for ch in w:
        c = {"p": "P", "f": "P", "b": "P", "v": "P", "t": "T", "d": "T", "k": "K", "g": "K", "s": "S", "z": "S", "j": "S", "S": "S", "K": "K",
             "m": "M", "n": "N", "l": "L", "r": "L"}.get(ch, "")
        if ch == "r" and out and out[-1] == "L":
            continue
        if c and (not out or out[-1] != c):
            out.append(c)
    return "".join(out)


PARTICLES = {"", "은", "는", "이", "가", "을", "를", "의", "와", "과", "도", "에게", "이다", "였다", "이나", "처럼", "까지", "부터", "에", "이라는", "라는", "보다", "만", "조차"}


def ko_name_for(latin, text):
    """본문에서 라틴 성(surname)에 해당할 법한 한글 낱말을 찾는다."""
    ls0 = la_skel(latin)
    if len(ls0) < 2:
        return None
    variants = {ls0, re.sub(r"L(?=[PTKSMN])", "", ls0)}
    best = None
    for m in re.finditer(r"[가-힣]{2,6}", text):
        w = m.group(0)
        prev = re.search(r"([가-힣]+)\s$", text[max(0, m.start() - 8):m.start()])
        name_ctx = bool(prev) and prev.group(1)[-1] not in "은는이가을를의에도와과로고다며서면게며요" and len(prev.group(1)) <= 4
        for cut in range(len(w), 1, -1):
            sub = w[:cut]
            if w[cut:] not in PARTICLES:
                continue
            ks = re.sub(r"(.)\1+", r"\1", ko_skel(sub))
            for ls in variants:
                if len(ls) < 3 or (len(ls) < 5 and not name_ctx):
                    continue
                if ks == ls:
                    return sub
    return best


def ref_keys(r, text=""):
    keys = []
    first = re.split(r"[,(]", r)[0]
    for w in re.findall(r"[A-Z][a-zA-Z'\-]{2,}", first)[:1]:
        keys.append(("name", w))
        kn = ko_name_for(w, text) if text else None
        if kn:
            keys.append(("name", kn))
    for w in re.findall(r"[가-힣]{2,}", first)[:1]:
        if w not in {"연구", "자료", "연구소", "학문", "기사", "소개", "웃음"}:
            keys.append(("name", w))
    m = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", r)
    if m:
        keys.append(("year", m.group(1)))
    return keys


def place_footnotes(c, items):
    """원본 마크다운에 각주 표시 [[FN:k]]를 넣는다. 반환: 새 마크다운, 배치된 번호 집합."""
    text = c["orig"]
    lines = text.split("\n")
    placed = {}
    used_pos = set()
    for k, r in enumerate(items, 1):
        for kind, key in ref_keys(r, text):
            pat = re.escape(key) + (r"(?:년|\))?" if kind == "year" else (r"(?:[A-Za-z]*)" if key.isascii() else ""))
            done = False
            for li, line in enumerate(lines):
                if line.lstrip().startswith(("#", "|", "===")) or not line.strip():
                    continue
                for m in re.finditer(pat, line):
                    if kind == "year" and not re.match(r"(?<!\d)" + key + r"(?!\d)", line[m.start():m.start() + 4 + 1].ljust(5)[:4] + " "):
                        pass
                    if kind == "year":
                        pre = line[m.start() - 1:m.start()] if m.start() else ""
                        post = line[m.start() + 4:m.start() + 5]
                        if pre.isdigit() or post.isdigit():
                            continue
                    pos = (li, m.end())
                    if pos in used_pos:
                        continue
                    # 링크·굵게 표시 안쪽은 피한다
                    before = line[:m.end()]
                    if before.count("[") > before.count("]") or before.count("**") % 2:
                        end = line.find("**", m.end()) + 2 if before.count("**") % 2 else line.find("]", m.end())
                        if end <= 1:
                            continue
                        if before.count("[") > before.count("]"):
                            pclose = line.find(")", end)
                            end = pclose + 1 if pclose > 0 and line[end:end + 1] == "(" else end + 1
                        pos = (li, end)
                    used_pos.add(pos)
                    placed[k] = pos
                    done = True
                    break
                if done:
                    break
            if done:
                break
    # 뒤에서부터 삽입
    ins = collections.defaultdict(list)
    for k, pos in placed.items():
        ins[pos].append(k)
    for (li, col) in sorted(ins, reverse=True):
        mark = "".join(f"[[FN:{k}]]" for k in sorted(ins[(li, col)]))
        lines[li] = lines[li][:col] + mark + lines[li][col:]
    return "\n".join(lines), set(placed)


def chapter_html(c, idx):
    cid = c["id"]
    items = ref_items(c["refs"])
    src, placed = place_footnotes(c, items)
    body = md(src)

    def fn(m):
        k = int(m.group(1))
        r = items[k - 1]
        return (f'<a class="fr" id="{aid(f"fr-{cid}-{k}")}" href="#ref-{cid}-{k}">{k}</a>'
                f'<span class="fn"><a class="fnn" href="#ref-{cid}-{k}">{k}</a> {inline_md(r)}</span>')
    body = re.sub(r"\[\[FN:(\d+)\]\]", fn, body)
    body = link_html(body)
    body = re.sub(r"<h(\d)>", lambda m: f'<h{min(6, int(m.group(1)) + 2)} class="sub">', body)
    body = re.sub(r"</h(\d)>", lambda m: f"</h{min(6, int(m.group(1)) + 2)}>", body)
    refs = ""
    if items:
        li = []
        for k, r in enumerate(items, 1):
            back = f' <a class="back" href="#fr-{cid}-{k}">↩ 본문</a>' if k in placed else ""
            li.append(f'<li id="{aid(f"ref-{cid}-{k}")}">{link_html(inline_md(r))}{back}</li>')
        refs = f'<section class="refs"><h4 class="nobm">참고 문헌</h4><ol>{"".join(li)}</ol></section>'
    keys = f'<div class="keys"><h4 class="nobm">이 장의 핵심</h4>{link_html(md(c["keys"]))}</div>' if c["keys"] else ""
    read = ""
    if c["read"]:
        r = link_html(md(c["read"]))
        r = re.sub(r"<h(\d)>", lambda m: f'<h{min(6, int(m.group(1)) + 2)} class="sub">', r)
        r = re.sub(r"</h(\d)>", lambda m: f"</h{min(6, int(m.group(1)) + 2)}>", r)
        read = f'<section class="readmode"><div class="rm-tag" id="{aid("rm-" + cid)}">읽기모드 — 같은 내용을 짧고 쉽게</div>{r}</section>'
    vi = list(VOL).index(c["vol"])
    return f'''<article class="chapter" id="{aid("ch-" + cid)}" style="--c:{build.COVERS[vi]}">
<div class="ch-k">제{int(c["vol"][1:])}권 · {cid[4:].replace("C", "")}장</div>
<h3 class="ch-t">{esc(c["title"])}</h3>{f'<p class="ch-lede">{esc(c["lede"])}</p>' if c["lede"] else ""}
<div class="ch-body">{body}</div>{keys}{refs}{read}</article>'''


# ---------- 언어 ----------
def lang_html(l):
    out = [f'<section class="lang" id="{aid("lang-" + l["code"])}" style="--c:{l["color"]}">'
           f'<div class="lang-head">{langmod.emblem(l, "md")}<div><h3 class="l-t">{esc(l["name"])} <small>{esc(l["native"])}</small></h3>'
           f'<p class="ch-lede">{esc(l["tagline"])}</p><p class="small">사용자 {esc(l["speakers"])} · 예시 {len(l["examples"])}개</p></div></div>']
    out.append(f'<div class="lsum">{link_html(langmod.paras(l["summary"]))}</div>')
    od = l.get("order_demo")
    if od:
        out.append(f'<figure class="fig"><figcaption>{esc(od["label"])}</figcaption>{langmod.order_html(od, l["color"])}<p>{esc(od.get("note", ""))}</p></figure>')
    out.append('<h4 class="sub">언어 구조가 웃음에 주는 재료</h4><div class="traits">' + "".join(
        f'<div class="trait"><b>{esc(t["name"])}</b><p>{langmod.md_inline(t["detail"])}</p><p class="eff">→ {langmod.md_inline(t["effect"])}</p></div>' for t in l["traits"]) + "</div>")
    out.append('<h4 class="sub">장르의 역사</h4><ol class="genres">' + "".join(
        f'<li><span class="g-p">{esc(str(g["period"]))}</span> <b>{esc(g["name"])}</b> — {esc(g["detail"])}</li>' for g in l["genres"]) + "</ol>")
    out.append('<h4 class="sub">예시 해부</h4>')
    for e in l["examples"]:
        lines, inn = [], False
        for x in e.get("original", "").strip().split("\n"):
            t = x.strip()
            if t[:1] in "(（":
                inn = True
            cls = ' class="narr"' if inn else ""
            if inn and t[-1:] in ")）":
                inn = False
            lines.append(f'<div dir="auto"{cls}>{esc(x)}</div>')
        gloss = "".join(f'<tr><td lang="{l["code"]}">{esc(str(a))}</td><td>{esc(", ".join(map(str, b)))}</td></tr>' for a, *b in e.get("gloss", []))
        pats = " · ".join(f'<a class="xr" href="#{p}">{esc(next((x["name_ko"].split("(")[0].strip() for x in labdb.PATTERNS if x["pattern_id"] == p), p))}</a>' for p in e.get("patterns", []))
        labc = " · ".join(f'<a class="xr" href="#case-{x}">{x}</a>' for x in e.get("lab_cases", []) if x in labdb.CASE)
        out.append(f'''<div class="ex" id="{aid(e["id"])}"><div class="ex-top"><div class="ex-h"><span class="ex-id">{e["id"]}</span> <b>{esc(e["title"])}</b><div class="small">{esc(e.get("type", ""))}</div></div>
<div class="ex-orig" lang="{l["code"]}">{"".join(lines)}</div>{f'<div class="ex-rom">{esc(e["roman"])}</div>' if e.get("roman") else ""}
<p class="ex-tr"><span class="tag">우리말</span> {esc(e.get("translation", ""))}</p></div>
<table class="gloss">{gloss}</table>
{langmod.fork_html(e["fork"], l["color"]) if e.get("fork") else ""}
<table class="b3"><tr><th>① 셋업</th><th>② 전환 장치</th><th>③ 펀치</th></tr><tr><td>{esc(e.get("setup", ""))}</td><td>{esc(e.get("pivot", ""))}</td><td>{esc(e.get("punch", ""))}</td></tr></table>
<div class="why"><b>왜 웃긴가</b> {link_html(esc(e.get("why", "")))}</div>
<p class="small">기법: {pats} &nbsp;·&nbsp; 번역 생존도 {langmod.meter(e.get("survival"))} — {esc(e.get("survival_note", ""))}{f" · 연구소 사례 {labc}" if labc else ""}</p></div>''')
    if l.get("compare_notes"):
        out.append(f'<div class="note-box"><b>다른 언어와 비교</b>{link_html(langmod.paras(l["compare_notes"]).replace(chr(39) + "compare.html", "#lang-compare"))}</div>')
    out.append("</section>")
    return "".join(out).replace('href="compare.html"', 'href="#lang-compare"')


def compare_html():
    allex = {e["id"]: (e, l) for l in LANGS for e in l["examples"]}
    out = [f'<section class="lang" id="{aid("lang-compare")}"><h3 class="l-t">같은 구조, 다른 언어</h3>']
    rows = []
    for l in sorted(LANGS, key=lambda l: -sum(e.get("survival", 0) for e in l["examples"]) / len(l["examples"])):
        avg = sum(e.get("survival", 0) for e in l["examples"]) / len(l["examples"])
        rows.append((l["name"], avg, l["color"], f"#lang-{l['code']}"))
    out.append(f'<figure class="fig"><figcaption>언어별 평균 번역 생존도 (이 책의 예시 기준)</figcaption>{svg_pdf(langmod.bar_chart(rows))}</figure>')
    for title, desc, ids in langmod.THEMES:
        cells = []
        for i in ids:
            if i in allex:
                e, l = allex[i]
                cells.append(f'<li><a class="xr" href="#{i}">{i}</a> {esc(l["name"])} · {esc(e["title"])} — <span lang="{l["code"]}">{esc(e["original"].strip().splitlines()[0][:60])}</span></li>')
        out.append(f'<h4 class="sub">{esc(title)}</h4><p class="small">{esc(desc)}</p><ul class="tl">{"".join(cells)}</ul>')
    out.append("</section>")
    return "".join(out)


# ---------- 부록 ----------
def appendix_cases():
    out = []
    for c in labdb.CASES:
        cid = c["case_id"]
        det = labdb.DET.get(cid) or {}
        st = det.get("stimulus") or {}
        ax = labdb.axes_of(cid)
        rows = []
        for n in range(1, 19):
            k = f"U{n:02d}"
            v, s, lab = labdb.axval(ax.get(k))
            if v:
                lab = lab if lab and lab != k else labdb.UHN_LABELS[n - 1]
                rows.append(f'<tr><td>{k} {esc(lab)}</td><td>{esc(str(v))}</td><td class="axs ax-{esc(s or "")}">{esc(labdb.AX_STATUS.get(s, s or ""))}</td></tr>')
        s = labdb.SRC.get(c["source_id"]) or {}
        out.append(f'''<div class="case" id="{aid("case-" + cid)}"><div class="case-h"><span class="ex-id">{cid}</span> <b>{esc(c["title"])}</b>
<div class="small">{esc(labdb.EPI.get(c["epistemic_type"], ("?", ""))[0])}({esc(c["epistemic_type"] or "")}) · {esc(labdb.CORPUS.get(c["corpus_type"], c["corpus_type"]))} · 출처 {f'<a class="xr" href="#{s["source_id"]}">{s["source_id"]}</a>' if s else "—"}</div></div>
<p>{esc(c["summary"] or "")}</p>{f'<p class="small"><b>자극</b> {esc(st["raw_excerpt"])}</p>' if st.get("raw_excerpt") else ""}
{f'<table class="uhn">{"".join(rows)}</table>' if rows else ""}</div>''')
    return "".join(out)


def appendix_theories():
    cnt_by = collections.defaultdict(list)
    for x in labdb.COUNTERS:
        cnt_by[x["target_id"]].append(x)
    out = ['<h3 class="ap-s">이론</h3>']
    for t in labdb.THEORIES:
        cx = "".join(f'<p class="small" id="{aid(x["counter_id"])}"><b>반례 {x["counter_id"]}</b> {link_html(esc(x["description"]))}</p>' for x in cnt_by.get(t["theory_id"], []))
        out.append(f'<div class="ent" id="{aid(t["theory_id"])}"><b>{t["theory_id"]} {esc(t["name_ko"])}</b> <span class="small">{esc(t["name_en"])} · {esc(t.get("proponents") or "")}</span>'
                   f'<p>{esc(t["core_claim"] or "")}</p><p class="small"><b>한계</b> {esc(t.get("known_limits") or "")}</p>{cx}</div>')
    out.append('<h3 class="ap-s">웃음의 기술(패턴)</h3>')
    for p in labdb.PATTERNS:
        out.append(f'<div class="ent" id="{aid(p["pattern_id"])}"><b>{p["pattern_id"]} {esc(p["name_ko"])}</b><p>{esc(p.get("definition") or "")}</p></div>')
    for x in labdb.COUNTERS:
        if x["counter_id"] not in ANCHORS:
            out.append(f'<p class="small" id="{aid(x["counter_id"])}"><b>반례 {x["counter_id"]}</b> {link_html(esc(x["description"]))}</p>')
    return "".join(out)


def appendix_concepts():
    lens = [("lexical_def", "사전"), ("etymology", "어원"), ("philosophical_def", "철학"), ("psychological_def", "심리학"),
            ("biological_def", "생물학"), ("sociological_def", "사회학"), ("linguistic_def", "언어학"), ("operational_def", "측정 정의")]
    out = []
    for c in labdb.CONCEPTS:
        rows = "".join(f"<tr><td>{lab}</td><td>{esc(c.get(k) or '')}</td></tr>" for k, lab in lens if c.get(k))
        out.append(f'<div class="ent" id="{aid(c["concept_id"])}"><b>{c["concept_id"]} {esc(c["term_ko"])}</b> <span class="small">{esc(c["term_en"])}</span><table class="lens">{rows}</table>'
                   + (f'<p class="small"><b>한계</b> {esc(c["existing_limits"])}</p>' if c.get("existing_limits") else "")
                   + (f'<p class="small"><b>후보 정의</b> {esc(c["candidate_def"])}</p>' if c.get("candidate_def") else "") + "</div>")
    return "".join(out)


def appendix_hyps():
    out = []
    for h in labdb.HYPS:
        rows = [("근거", h.get("rationale")), ("반증 조건", h.get("falsification_conditions")), ("독립변수", h.get("iv")), ("종속변수", h.get("dv")),
                ("통제", h.get("controls")), ("측정", h.get("measurement_method")), ("근거 메모", h.get("evidence_notes"))]
        tr = "".join(f"<tr><td>{a}</td><td>{link_html(esc(b))}</td></tr>" for a, b in rows if b)
        out.append(f'<div class="ent" id="{aid(h["hypothesis_id"])}"><b>{h["hypothesis_id"]} {esc(h["title"])}</b> <span class="small">상태: {esc(h.get("status") or "")}</span><p>{esc(h["statement"])}</p><table class="lens">{tr}</table></div>')
    return "".join(out)


def appendix_divisions():
    out = []
    g_ch = collections.defaultdict(list)
    for c in CHS:
        for g in re.findall(r"G\d{2}", c["links"] or ""):
            g_ch[g].append(c["id"])
    for did, dv in labdb.DIVS.items():
        out.append(f'<div class="ent" id="{aid(did)}"><b>{did} {esc(dv["name_ko"])}</b> <span class="small">{esc(dv["name_en"])}</span><p class="small">{esc(dv.get("description") or "")}</p><ul class="tl">')
        for f in [f for f in labdb.FIELDS.values() if f["division_id"] == did]:
            chs = " ".join(f'<a class="xr" href="#ch-{x}">{x[1:3].lstrip("0")}-{x[5:].lstrip("0")}</a>' for x in g_ch.get(f["field_id"], []))
            out.append(f'<li id="{aid(f["field_id"])}"><b>{f["field_id"]} {esc(f["name_ko"])}</b> — “{esc(f.get("core_question") or "")}” {("<br><span class=small>이 책: " + chs + "</span>") if chs else ""}</li>')
        out.append("</ul></div>")
    out.append('<h3 class="ap-s">연구 프로젝트</h3>')
    for p in labdb.PROJECTS:
        out.append(f'<div class="ent" id="{aid(p["project_id"])}"><b>{p["project_id"]} {esc(p["title"])}</b><p class="small">{esc(p.get("objective") or "")}</p>'
                   + (f'<p class="small">남은 질문 — {esc(p["open_questions"])}</p>' if p.get("open_questions") else "")
                   + f'<p class="small">{link_html(esc((p.get("linked_hypotheses") or "") + " " + (p.get("linked_cases") or "")))}</p></div>')
    return "".join(out)


def appendix_people():
    out = []
    for x in labdb.LAB["creators"]["lang_summary"]:
        lc = x["language_code"]
        ss = sorted([s for s in labdb.SLOTS if s["language_code"] == lc], key=lambda s: s["decade"])
        by = collections.defaultdict(list)
        for s in ss:
            by[s["decade"]].append(s)
        rows = "".join(f'<tr><td>{esc(d)}</td><td>{" · ".join(esc(s["actor_name"] or "") + (f" <i>({esc(s.get(chr(99)+"reator_role") or "")})</i>" if s.get("creator_role") else "") for s in by[d])}</td></tr>' for d in sorted(by))
        out.append(f'<h4 class="sub">{esc(x["language_name"])} <span class="small">{len(ss)}명</span></h4><table class="ppl">{rows}</table>')
    return "".join(out)


def appendix_sources():
    out = []
    for s in sorted(labdb.SOURCES, key=lambda s: s["source_id"]):
        url = s.get("url") or (f"https://doi.org/{s['doi']}" if s.get("doi") else "")
        st = labdb.SRC_STATUS.get(s.get("source_status"), (s.get("source_status") or "", ""))[0]
        out.append(f'<li id="{aid(s["source_id"])}"><b>{s["source_id"]}</b> {esc(s.get("authors") or "")} ({esc(str(s.get("year") or "n.d."))}). <i>{esc(s.get("title") or "")}</i>. {esc(s.get("venue") or "")}'
                   f' <span class="small">[{esc(st)}]</span>{f" <a href={chr(34)}{esc(url)}{chr(34)}>링크</a>" if url else ""}</li>')
    return f'<ul class="bib">{"".join(out)}</ul>'


def appendix_reports():
    out = []
    for g in labdb.GROUPS:
        out.append(f'<h3 class="ap-s">{esc(g["category"])}</h3>')
        for f in g["files"]:
            p = f["rel_path"]
            if p not in labdb.DOCS:
                continue
            h = link_html(md(labdb.DOCS[p]))
            h = re.sub(r"<h1>.*?</h1>", "", h, count=1, flags=re.S)
            h = re.sub(r"<h(\d)>", lambda m: f'<h{min(6, int(m.group(1)) + 3)} class="sub">', h)
            h = re.sub(r"</h(\d)>", lambda m: f"</h{min(6, int(m.group(1)) + 3)}>", h)
            rid = "rep-" + labdb.doc_slug(p)
            out.append(f'<section class="report" id="{aid(rid)}"><h4 class="rep-t">{esc(labdb.doc_title(p))}</h4><div class="small">{esc(p)}</div>{h}</section>')
    return "".join(out)


def appendix_academy():
    out = []
    for x in labdb.LAB["academy"]["curricula"] + labdb.LAB["academy"]["exams"]:
        name = x["name"].replace(".md", "").replace("_", " ")
        h = link_html(md(x["content"]))
        h = re.sub(r"<h1>.*?</h1>", "", h, count=1, flags=re.S)
        h = re.sub(r"<h(\d)>", lambda m: f'<h{min(6, int(m.group(1)) + 3)} class="sub">', h)
        h = re.sub(r"</h(\d)>", lambda m: f"</h{min(6, int(m.group(1)) + 3)}>", h)
        out.append(f'<section class="report"><h4 class="rep-t">{esc(name)}</h4>{h}</section>')
    return "".join(out)


LBFILL = {"0": ("#f6d9c8", "#e3b79e"), "1": ("#d6e6e3", "#a9c9c3"), "2": ("#e7dcf0", "#c6b2d9"), "3": ("#efe4c4", "#d8c690")}


def svg_pdf(svg):
    """WeasyPrint는 문서 CSS를 SVG 안에 적용하지 않으므로 색을 속성으로 넣는다."""
    def grp(m):
        f, st = LBFILL[m.group(1)]
        body = m.group(2).replace("<rect ", f'<rect fill="{f}" stroke="{st}" stroke-width="1.5" ').replace('class="lbt"', f'fill="{f}" stroke="{st}" stroke-width="1.5"')
        return f'<g class="lb lb{m.group(1)}"{body}</g>'
    svg = re.sub(r'<g class="lb lb(\d)"(.*?)</g>', grp, svg, flags=re.S)
    rep = {'class="lbx"': 'fill="#2a2018" font-size="19" font-weight="700" font-family="Noto Sans CJK KR, Noto Naskh Arabic, Noto Serif Devanagari"',
           'class="lbl"': 'fill="#7a6f62" font-size="11" font-family="Noto Sans CJK KR"',
           'class="svc-l"': 'fill="#4a3e33" font-size="13" font-family="Noto Sans CJK KR"', 'class="svc-bg"': 'fill="#efe6d6"',
           'class="svc-v"': 'fill="#8a7f72" font-size="12" font-family="Noto Sans CJK KR"'}
    for a, b in rep.items():
        svg = svg.replace(a, b)
    svg = svg.replace(">हाहाहा<", ">hā-hā-hā<")
    return svg


# ---------- 조립 ----------
def toc_line(href, label, lvl, sub=""):
    return f'<li class="t{lvl}"><a href="#{href}"><span class="tl-l">{label}{f" <small>{sub}</small>" if sub else ""}</span></a></li>'


def assemble():
    parts, toc = [], []
    # 1부
    parts.append(f'<section class="part" id="{aid("part-1")}"><div class="part-no">제1부</div><h1 class="pt">웃음학 전집</h1><p>열두 권 · 백팔십 장</p></section>')
    toc.append(toc_line("part-1", "제1부 웃음학 전집", 1))
    for vi, (vid, vm) in enumerate(VOL.items()):
        intro = link_html(md(vm.get("intro") or ""))
        parts.append(f'<section class="vol" id="{aid("vol-" + vid)}" style="--c:{build.COVERS[vi]}"><div class="vol-band">{art.vol_motif(vi)}<div class="vol-no">제{vi + 1}권</div>'
                     f'<h2 class="vt">{esc(vm["name"])}</h2><p class="vol-blurb">{esc(vm["blurb"])}</p></div><div class="vol-intro">{intro}</div></section>')
        toc.append(toc_line("vol-" + vid, f"제{vi + 1}권 {esc(vm['name'])}", 2))
        for c in [c for c in CHS if c["vol"] == vid]:
            parts.append(chapter_html(c, 0))
            toc.append(toc_line("ch-" + c["id"], f"{int(c['id'][5:])}. {esc(c['title'])}", 3))
    # 2부
    parts.append(f'<section class="part" id="{aid("part-2")}"><div class="part-no">제2부</div><h1 class="pt">세계 언어의 웃음</h1><p>열한 개 언어 · 예시 {sum(len(l["examples"]) for l in LANGS)}개</p></section>')
    toc.append(toc_line("part-2", "제2부 세계 언어의 웃음", 1))
    for l in LANGS:
        parts.append(lang_html(l))
        toc.append(toc_line("lang-" + l["code"], esc(l["name"]), 3, esc(l["tagline"])))
    parts.append(compare_html())
    toc.append(toc_line("lang-compare", "같은 구조, 다른 언어", 3))
    # 3부 부록
    parts.append(f'<section class="part" id="{aid("part-3")}"><div class="part-no">제3부</div><h1 class="pt">부록 — 연구소 자료</h1><p>GELOTOLOGY LAB 데이터베이스 {esc(labdb.LAB["release_id"])}</p></section>')
    toc.append(toc_line("part-3", "제3부 부록 — 연구소 자료", 1))
    aps = [("ap-cases", f"A. 사례 해부 {len(labdb.CASES)}건", appendix_cases()),
           ("ap-theories", f"B. 이론 {len(labdb.THEORIES)} · 웃음의 기술 {len(labdb.PATTERNS)} · 반례", appendix_theories()),
           ("ap-concepts", f"C. 개념 사전 {len(labdb.CONCEPTS)}", appendix_concepts()),
           ("ap-hyps", f"D. 가설 {len(labdb.HYPS)}", appendix_hyps()),
           ("ap-divs", "E. 학문 지도 — 12본부 · 36분과 · 15프로젝트", appendix_divisions()),
           ("ap-people", f"F. 인류를 웃긴 사람들 {len(labdb.SLOTS)}명", appendix_people()),
           ("ap-academy", "G. 학습실 — 교재와 구술시험", appendix_academy()),
           ("ap-reports", f"H. 연구 보고서 {len(labdb.DOCS)}편", appendix_reports()),
           ("ap-sources", f"I. 문헌함 {len(labdb.SOURCES)}건", appendix_sources())]
    for i, t, h in aps:
        parts.append(f'<section class="appendix" id="{aid(i)}"><h2 class="at">{t}</h2>{h}</section>')
        toc.append(toc_line(i, t, 2))
    cover = f'''<section class="cover"><div class="c-art">{svg_pdf(art.laugh_cloud())}</div><div class="c-k">GELOTOLOGY</div><h1 class="c-t">웃음학</h1>
<p class="c-s">사람은 왜, 무엇에, 어떻게 웃는가</p><p class="c-m">열두 권 · 백팔십 장 · 열한 개 언어 · 연구소 자료</p><p class="c-d">전자책 PDF판 · {time.strftime("%Y년 %m월 %d일")}</p></section>'''
    about = build.md((ROOT / "content/intro.md").read_text(encoding="utf-8"))
    guide = f'''<section class="front" id="{aid("guide")}"><h2 class="ft">일러두기</h2>
<ul><li><b>각주</b>: 본문의 작은 위첨자 숫자를 누르면 장 끝 <i>참고 문헌</i>으로 가고, 그 항목의 <i>↩ 본문</i>을 누르면 돌아옵니다. 같은 문헌은 그 쪽 아래 각주에도 적혀 있습니다.</li>
<li><b>상호 참조</b>: 본문의 '3권 4장' 같은 표현, 연구소 번호(COR-…, THY-…, PAT-…, CON-…, HY-…, SRC-…, G01…)는 모두 눌러서 해당 장이나 부록으로 갈 수 있습니다.</li>
<li><b>차례와 책갈피</b>: 차례의 모든 줄은 링크이며, PDF 뷰어의 책갈피(개요) 창에 부·권·장이 계층으로 들어 있습니다.</li>
<li><b>두 가지 판</b>: 각 장은 원본 다음에 같은 내용을 짧고 쉽게 다시 쓴 <i>읽기모드</i>가 이어집니다.</li>
<li><b>그림</b>: 모든 그림은 직접 그린 벡터 그림입니다. 실존 인물의 사진은 싣지 않았습니다.</li>
<li><b>온라인판</b>: {SITE}</li></ul>{about}</section>'''
    tocsec = f'<section class="toc" id="{aid("toc")}"><h2 class="ft">차례</h2><ul>{"".join(toc)}</ul></section>'
    body = cover + tocsec + guide + "".join(parts)
    # 존재하지 않는 내부 앵커 링크는 풀어 둔다
    def fix(m):
        t = m.group(2)
        return m.group(0) if t in ANCHORS else m.group(3)
    body = re.sub(r'<a class="xr" href="#([^"]*)"', lambda m: m.group(0), body)
    body = re.sub(r'(<a class="xr" href="#([^"]+)">)(.*?)</a>', lambda m: m.group(0) if m.group(2) in ANCHORS else m.group(3), body)
    css = (ROOT / "tools/pdfbook.css").read_text(encoding="utf-8")
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>웃음학 — 사람은 왜, 무엇에, 어떻게 웃는가</title><meta name="author" content="웃음학 (GELOTOLOGY)"><style>{css}</style></head><body>{body}</body></html>'


if __name__ == "__main__":
    t0 = time.time()
    h = assemble()
    out_html = Path("/home/claude/pdfwork/book.html")
    out_html.parent.mkdir(exist_ok=True)
    out_html.write_text(h, encoding="utf-8")
    print("html", len(h), "anchors", len(ANCHORS), round(time.time() - t0, 1), "s", flush=True)
    if "--html" in sys.argv:
        sys.exit()
    from weasyprint import HTML
    doc = HTML(string=h, base_url=str(ROOT)).render()
    print("pages", len(doc.pages), round(time.time() - t0, 1), "s", flush=True)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ROOT / "assets/gelotology-book.pdf"
    doc.write_pdf(out)
    print("pdf", out, out.stat().st_size, round(time.time() - t0, 1), "s")
