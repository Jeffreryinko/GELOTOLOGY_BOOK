"""언어별 유머 구조 페이지 (content/languages/*.yaml) + SVG 도해."""
import collections, html, json, re
from pathlib import Path

import yaml

import labdb

ROOT = Path(__file__).resolve().parent.parent
esc = html.escape
ORDER = ["ko", "en", "ja", "zh", "fr", "de", "es", "ru", "ar", "hi", "grc"]
SLOT_LANG = {"ko": "ko", "en": "en", "ja": "ja", "zh": "zh", "fr": "fr", "de": "de", "es": "es", "ru": "ru", "ar": "ar", "hi": "hi"}
STIM_LANG = {"ko": ["ko"], "en": ["en"], "zh": ["zh", "zh-yue"], "grc": ["grc", "la"]}


def load():
    langs = []
    for code in ORDER:
        f = ROOT / "content/languages" / f"{code}.yaml"
        if f.exists():
            langs.append(yaml.safe_load(f.read_text(encoding="utf-8")))
    return langs


def md_inline(t):
    t = esc(t or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def paras(t):
    return "".join(f"<p>{md_inline(p.strip())}</p>" for p in (t or "").split("\n") if p.strip())


# ---------- SVG 도해 ----------
def wrap(text, n):
    text = str(text or "")
    out, cur = [], ""
    for ch in text:
        cur += ch
        w = sum(2 if ord(c) > 0x2E80 else 1 for c in cur)
        if w >= n * 2 and ch in " ,.·:)/":
            out.append(cur.strip()); cur = ""
        elif w >= n * 2 + 6:
            out.append(cur.strip()); cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out[:4]


def tspans(lines, x, y, lh=18):
    return "".join(f'<tspan x="{x}" y="{y + i * lh}">{esc(l)}</tspan>' for i, l in enumerate(lines))


def fork_svg(fork, color):
    """한 낱말이 두 뜻으로 갈라지는 그림."""
    word, a, b = fork
    la, lb = wrap(a, 14), wrap(b, 14)
    bh = 44 + max(len(la), len(lb)) * 20
    h = 122 + bh + 6
    return f'''<svg class="fork" viewBox="0 0 640 {h}" role="img" aria-label="{esc(word)}: {esc(a)} / {esc(b)}">
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="svf-ar"/></marker></defs>
<rect x="215" y="14" width="210" height="52" rx="26" style="fill:{color}"/>
<text x="320" y="47" text-anchor="middle" class="svf-w">{esc(word)}</text>
<path d="M290 68 C 250 100, 170 100, 150 118" class="svf-l" marker-end="url(#ah)"/>
<path d="M350 68 C 390 100, 470 100, 490 118" class="svf-l" marker-end="url(#ah)"/>
<rect x="20" y="122" width="270" height="{bh}" rx="14" class="svf-a"/>
<rect x="350" y="122" width="270" height="{bh}" rx="14" class="svf-b"/>
<text class="svf-k" x="36" y="144">뜻 ①</text><text class="svf-k" x="366" y="144">뜻 ②</text>
<text class="svf-t">{tspans(la, 36, 168, 20)}</text><text class="svf-t">{tspans(lb, 366, 168, 20)}</text>
</svg>'''


def fork_html(fork, color):
    word, a, b = fork
    return f'''<div class="forkh" style="--c:{color}"><div class="fk-w">{esc(word)}</div>
<svg class="fk-ar" viewBox="0 0 400 46" preserveAspectRatio="none" aria-hidden="true"><path d="M200 2 C 200 26, 100 20, 100 44 M200 2 C 200 26, 300 20, 300 44" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>
<div class="fk-2"><div class="fk-a"><b>뜻 ①</b>{esc(a)}</div><div class="fk-b"><b>뜻 ②</b>{esc(b)}</div></div></div>'''


def order_html(od, color):
    toks = od["tokens"]
    punch = od.get("punch", len(toks) - 1)
    chips = "".join(f'<span class="{"oc p" if i == punch else "oc"}">{esc(str(t))}</span>' for i, t in enumerate(toks))
    return f'<div class="orderh" style="--c:{color}">{chips}</div>'


def order_svg(od, color):
    toks = od["tokens"]
    punch = od.get("punch", len(toks) - 1)
    ws = [max(56, 18 + sum(15 if ord(c) > 0x2E80 else 9 for c in str(t))) for t in toks]
    rows, cur, cw = [], [], 0
    for i, w in enumerate(ws):
        if cw + w + 10 > 620 and cur:
            rows.append(cur); cur, cw = [], 0
        cur.append(i); cw += w + 10
    rows.append(cur)
    parts, y = [], 18
    for r in rows:
        x = 10
        for i in r:
            w = ws[i]
            cls = "svo-p" if i == punch else "svo-t"
            sty = f' style="fill:{color}"' if i == punch else ""
            parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="8" class="{cls}"{sty}/>'
                         f'<text x="{x + w / 2}" y="{y + 26}" text-anchor="middle" class="{"svo-pt" if i == punch else "svo-tt"}">{esc(str(toks[i]))}</text>')
            if i == punch:
                parts.append(f'<text x="{x + w / 2}" y="{y + 60}" text-anchor="middle" class="svo-lab">↑ 여기서 뜻이 뒤집힌다</text>')
            x += w + 10
        y += 72
    h = y + 4
    return f'<svg class="order" viewBox="0 0 640 {h}" role="img" aria-label="{esc(od["label"])}">{"".join(parts)}</svg>'


def beats_svg():
    """셋업 → 전환 → 펀치 긴장 곡선."""
    return '''<svg class="beats-curve" viewBox="0 0 600 70" aria-hidden="true">
<path d="M10 60 C 120 58, 200 40, 300 30 S 420 16, 440 12 L 452 62 C 500 60, 560 60, 590 60" class="svb-c"/>
<circle cx="440" cy="12" r="5" class="svb-d"/><text x="448" y="12" class="svb-t">펀치</text>
<text x="20" y="50" class="svb-t">셋업 — 기대가 쌓인다</text><text x="250" y="22" class="svb-t">전환</text></svg>'''


def meter(n):
    n = int(n or 0)
    dots = "".join(f'<i class="{"on" if k < n else ""}"></i>' for k in range(5))
    lab = ["번역하면 사라짐", "거의 사라짐", "설명이 필요", "절반쯤 살아남음", "대부분 살아남음", "그대로 통함"][max(0, min(5, n))]
    return f'<span class="meter" title="번역 생존도 {n}/5">{dots}<b>{lab}</b></span>'


def emblem(l, size="lg"):
    return f'<span class="emb emb-{size}" style="--c:{l["color"]}"><span>{esc(l["glyph"])}</span></span>'


def pat_chips(ids, up="../"):
    out = []
    pm = {p["pattern_id"]: p for p in labdb.PATTERNS}
    for i in ids or []:
        p = pm.get(i)
        name = p["name_ko"].split("(")[0].strip() if p else i
        out.append(f'<a class="pchip" href="{up}theories/index.html#{i}">{esc(name)}</a>')
    return "".join(out)


# ---------- 페이지 ----------
def example_block(e, l, up="../"):
    gloss = "".join(f"<tr><td lang=\"{l['code']}\">{esc(str(a))}</td><td>{esc(", ".join(map(str, b)))}</td></tr>" for a, *b in e.get("gloss", []))
    lab = ""
    if e.get("lab_cases"):
        lab = '<div class="rel">연구소 사례: ' + " · ".join(f'<a href="{up}cases/{c}.html">{c} {esc(labdb.CASE[c]["title"][:30]) if c in labdb.CASE else ""}</a>' for c in e["lab_cases"]) + "</div>"
    lines, inn = [], False
    for x in e.get("original", "").strip().split("\n"):
        t = x.strip()
        if t[:1] in "(（":
            inn = True
        cls = ' class="narr"' if inn else ""
        if inn and t[-1:] in ")）":
            inn = False
        lines.append(f'<div dir="auto"{cls}>{esc(x)}</div>')
    orig = "".join(lines)
    return f'''<article class="ex" id="{e['id']}" style="--c:{l['color']}">
<header class="ex-h"><span class="ex-id">{e['id']}</span><h3>{esc(e['title'])}</h3><span class="ex-ty">{esc(e.get('type', ''))}</span></header>
<div class="ex-orig" lang="{l['code']}">{orig}</div>
{f'<div class="ex-rom">{esc(e["roman"])}</div>' if e.get("roman") else ''}
<div class="ex-tr"><span>우리말</span>{esc(e.get('translation', ''))}</div>
<details class="ex-gl" open><summary>낱말 풀이</summary><table class="gloss">{gloss}</table></details>
<div class="ex-fig">{fork_html(e['fork'], l['color']) if e.get('fork') else ''}</div>
<div class="beats">{beats_svg()}<div class="b3"><div><b>① 셋업</b><p>{esc(e.get('setup', ''))}</p></div><div><b>② 전환 장치</b><p>{esc(e.get('pivot', ''))}</p></div><div><b>③ 펀치</b><p>{esc(e.get('punch', ''))}</p></div></div></div>
<div class="ex-why"><b>왜 웃긴가</b><p>{labdb.linkify(esc(e.get('why', '')), up)}</p></div>
<div class="ex-foot"><div class="pchips">{pat_chips(e.get('patterns'), up)}</div>
<div class="ex-sv"><span class="k">번역 생존도</span>{meter(e.get('survival'))}<small>{esc(e.get('survival_note', ''))}</small></div></div>{lab}
</article>'''


def creators_block(code):
    lc = SLOT_LANG.get(code)
    if not lc:
        return ""
    ss = [s for s in labdb.SLOTS if s["language_code"] == lc]
    if not ss:
        return ""
    by = collections.defaultdict(list)
    for s in ss:
        by[s["decade"]].append(s)
    rows = "".join(f'<div class="tl-row"><span class="tl-d">{esc(d)}</span><span class="tl-n">' +
                   " · ".join(f'{esc(s["actor_name"] or "")}<small>{esc(s.get("creator_role") or "")}</small>' for s in by[d]) +
                   "</span></div>" for d in sorted(by))
    return f'<section class="lsec"><h2>시대별 웃음 창작자 <small>연구소 인물 지도 · {len(ss)}명 · 상태: 조사 중</small></h2><div class="tl">{rows}</div></section>'


def labcases_block(l, up="../"):
    codes = STIM_LANG.get(l["code"], [l["code"]])
    ids = []
    for c in labdb.CASES:
        st = (labdb.DET.get(c["case_id"]) or {}).get("stimulus") or {}
        if st.get("language_code") in codes:
            ids.append(c["case_id"])
    for e in l["examples"]:
        for c in e.get("lab_cases", []):
            if c not in ids and c in labdb.CASE:
                ids.append(c)
    if not ids:
        return ""
    return f'<section class="lsec"><h2>사례 해부실의 {esc(l["name"])} 사례 <small>{len(ids)}건</small></h2><div class="cgrid">' + "".join(labdb.case_card(labdb.CASE[i], up) for i in ids[:24]) + "</div></section>"


def build(OUT, page, langs):
    d = OUT / "languages"
    d.mkdir(exist_ok=True)
    allex = {e["id"]: (e, l) for l in langs for e in l["examples"]}
    for i, l in enumerate(langs):
        traits = "".join(f'<div class="trait"><h4>{esc(t["name"])}</h4><p>{md_inline(t["detail"])}</p><p class="eff">→ {md_inline(t["effect"])}</p></div>' for t in l["traits"])
        genres = "".join(f'<li><span class="g-p">{esc(str(g["period"]))}</span><b>{esc(g["name"])}</b><span>{esc(g["detail"])}</span></li>' for g in l["genres"])
        toc = "".join(f'<a href="#{e["id"]}"><span>{e["id"]}</span>{esc(e["title"])}</a>' for e in l["examples"])
        exs = "".join(example_block(e, l) for e in l["examples"])
        avg = sum(e.get("survival", 0) for e in l["examples"]) / len(l["examples"])
        prev_l, next_l = langs[i - 1], langs[(i + 1) % len(langs)]
        od = l.get("order_demo")
        body = f'''<section class="lhero" style="--c:{l['color']}"><div class="wrap">{emblem(l)}<div>
<div class="kicker-s"><a href="index.html">세계 언어의 웃음</a> · {esc(l['native'])}</div><h1>{esc(l['name'])}</h1><p class="lede">{esc(l['tagline'])}</p>
<div class="lmeta"><span>사용자 {esc(l['speakers'])}</span><span>예시 {len(l['examples'])}개</span><span>평균 번역 생존도 {avg:.1f}/5</span></div></div></div></section>
<div class="wrap lwrap"><aside class="ltoc"><b>이 페이지</b><a href="#s-sum">한눈에</a><a href="#s-trait">구조의 재료</a><a href="#s-gen">장르의 역사</a><a href="#s-ex">예시 {len(l['examples'])}</a>{toc}<a href="#s-more">더 보기</a></aside>
<div class="lmain"><section class="lsec" id="s-sum"><h2>한눈에</h2><div class="prose wide">{paras(l['summary'])}</div>
{f'<figure class="figbox"><figcaption>{esc(od["label"])}</figcaption>{order_html(od, l["color"])}<p>{esc(od.get("note", ""))}</p></figure>' if od else ''}</section>
<section class="lsec" id="s-trait"><h2>언어 구조가 웃음에 주는 재료</h2><div class="traits">{traits}</div></section>
<section class="lsec" id="s-gen"><h2>장르의 역사</h2><ol class="genres" style="--c:{l['color']}">{genres}</ol></section>
<section class="lsec" id="s-ex"><h2>예시 해부 <small>원문 · 발음 · 낱말 풀이 · 갈림길 그림 · 셋업/전환/펀치 · 번역 생존도</small></h2>{exs}</section>
<section class="lsec" id="s-more"><h2>다른 언어와 비교</h2><div class="prose wide">{paras(l.get('compare_notes', ''))}</div><p><a class="btn" href="compare.html">같은 구조, 다른 언어 — 비교표 보기</a></p></section>
{creators_block(l['code'])}{labcases_block(l)}
<nav class="pager"><a href="{prev_l['code']}.html"><small>이전 언어</small>{esc(prev_l['name'])}</a><a class="next" href="{next_l['code']}.html"><small>다음 언어</small>{esc(next_l['name'])}</a></nav></div></div>'''
        (d / f"{l['code']}.html").write_text(page(f"{l['name']}의 웃음 구조 — 웃음학", body, 1, desc=l["tagline"]), encoding="utf-8")

    # 허브
    cards = []
    for l in langs:
        e0 = l["examples"][0]
        cards.append(f'''<a class="lcard" href="{l['code']}.html" style="--c:{l['color']}">{emblem(l, 'md')}<div><h3>{esc(l['name'])} <small>{esc(l['native'])}</small></h3>
<p>{esc(l['tagline'])}</p><div class="lc-ex" lang="{l['code']}">{esc(e0['original'].splitlines()[0][:60])}</div><div class="meta">예시 {len(l['examples'])} · 장르 {len(l['genres'])}</div></div></a>''')
    total = sum(len(l["examples"]) for l in langs)
    body = f'''<section class="hero hero-lang"><div class="wrap"><div class="kicker-s">세계 언어의 웃음</div><h1>같은 웃음,<br>열한 개의 문법</h1>
<p class="lede">말장난은 언어마다 재료가 다르다. 동사가 끝에 오는 언어, 성조가 있는 언어, 높임말이 있는 언어는 각자 다른 곳에서 웃음을 만든다. {len(langs)}개 언어, {total}개 예시를 원문·발음·낱말 풀이·갈림길 그림으로 해부했다.</p>
<div class="cta"><a class="btn solid" href="compare.html">비교표부터 보기</a><a class="btn" href="ko.html">한국어부터</a></div></div></section>
<section class="section"><div class="wrap"><div class="howto"><div><b>읽는 법</b></div>
<div><span class="hi">갈림길 그림</span> 한 낱말이 어떻게 두 뜻으로 갈라지는지 보여 줍니다.</div>
<div><span class="hi">셋업 → 전환 → 펀치</span> 기대가 쌓이고, 장치가 작동하고, 뒤집히는 세 박자.</div>
<div><span class="hi">번역 생존도 ●●●○○</span> 다른 언어로 옮겼을 때 얼마나 살아남는지.</div></div>
<div class="lgrid">{''.join(cards)}</div></div></section>'''
    (d / "index.html").write_text(page("세계 언어의 웃음 — 웃음학", body, 1), encoding="utf-8")
    build_compare(d, page, langs, allex)


THEMES = [
    ("소리 겹침 말장난", "같은 소리, 다른 뜻. 거의 모든 언어에 있지만 번역하면 거의 사라진다.", ["KO-01", "EN-01", "JA-01", "ZH-02", "FR-01", "DE-06", "ES-01", "RU-01", "AR-04", "HI-03"]),
    ("'춥다'는 반응", "동아시아 세 언어는 실패한 말장난을 모두 온도로 말한다. 썰렁하다 · 寒い · 冷笑话.", ["KO-01", "JA-03", "ZH-06"]),
    ("글자 그대로 받아들이기", "질문의 의도 대신 글자를 따르는 아이와 얼간이. 2천 년 된 구조.", ["GRC-02", "DE-04", "ES-04", "KO-06", "HI-05", "AR-01"]),
    ("권력자를 공손하게 놀리기", "공손한 형식 안에 조롱을 숨긴다. 하인, 신하, 지방 청년.", ["KO-03", "ES-03", "LA-04", "AR-01", "HI-01"]),
    ("말할 수 없는 것을 말하기", "검열 아래에서는 공식 형식을 흉내 내 그 형식을 비운다.", ["ZH-03", "RU-02", "RU-03"]),
    ("말 층위가 어긋날 때", "높임말·문어·거창한 연설 말투를 엉뚱한 자리에 쓴다.", ["KO-04", "KO-09", "AR-05", "RU-06", "HI-06"]),
    ("둘이 서는 무대", "한 사람은 어긋나고, 한 사람은 바로잡는다. 보케·츳코미, 도우건·펑건.", ["JA-04", "ZH-04", "GRC-03", "AR-05"]),
    ("반복과 집착", "같은 말이 돌아올 때마다 커지는 웃음. 기계적 경직.", ["FR-04", "JA-08", "DE-08", "RU-04"]),
    ("바보인 척하는 현자", "엉뚱한 행동이 실은 가장 정확한 논리다.", ["AR-02", "AR-03", "HI-02", "JA-05"]),
    ("형식 놀이", "시 형식과 고정 틀이 셋업을 대신한다.", ["EN-05", "JA-07", "KO-05", "ES-05", "FR-02"]),
]


def bar_chart(rows, maxv=5):
    h = 30 * len(rows) + 30
    parts = []
    for i, (lab, v, color, href) in enumerate(rows):
        y = 10 + i * 30
        w = 380 * v / maxv
        parts.append(f'<a href="{href}"><text x="200" y="{y + 15}" text-anchor="end" class="svc-l">{esc(lab)}</text>'
                     f'<rect x="210" y="{y + 2}" width="380" height="18" rx="9" class="svc-bg"/><rect x="210" y="{y + 2}" width="{w:.1f}" height="18" rx="9" style="fill:{color}"/>'
                     f'<text x="{215 + w:.1f}" y="{y + 15}" class="svc-v">{v:.1f}</text></a>')
    return f'<svg class="chart" viewBox="0 0 620 {h}" role="img" aria-label="번역 생존도 막대 그래프">{"".join(parts)}</svg>'


def build_compare(d, page, langs, allex):
    lang_rows = []
    for l in sorted(langs, key=lambda l: -sum(e.get("survival", 0) for e in l["examples"]) / len(l["examples"])):
        avg = sum(e.get("survival", 0) for e in l["examples"]) / len(l["examples"])
        lang_rows.append((l["name"], avg, l["color"], f"{l['code']}.html"))
    # 기법별 생존도
    pm = {p["pattern_id"]: p["name_ko"].split("(")[0].strip() for p in labdb.PATTERNS}
    bypat = collections.defaultdict(list)
    for e, l in allex.values():
        for p in e.get("patterns", [])[:1]:
            bypat[p].append(e.get("survival", 0))
    pat_rows = [(pm.get(p, p), sum(v) / len(v), "#7a6f62", f"../theories/index.html#{p}") for p, v in sorted(bypat.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])) if len(v) >= 2]
    blocks = []
    for title, desc, ids in THEMES:
        cells = []
        for i in ids:
            if i not in allex:
                continue
            e, l = allex[i]
            first = e["original"].strip().splitlines()[0]
            cells.append(f'<a class="tcell" href="{l["code"]}.html#{i}" style="--c:{l["color"]}">{emblem(l, "sm")}<div><b>{esc(l["name"])} · {esc(e["title"])}</b>'
                         f'<span lang="{l["code"]}">{esc(first[:70])}</span><small>{esc(e["fork"][0]) if e.get("fork") else ""} {meter(e.get("survival"))}</small></div></a>')
        blocks.append(f'<section class="theme"><h3>{esc(title)}</h3><p class="sub">{esc(desc)}</p><div class="tcells">{"".join(cells)}</div></section>')
    # 언어 구조 매트릭스
    feats = [("동사가 끝에 (SOV)", {"ko", "ja", "hi", "de"}), ("성조", {"zh"}), ("문법적 높임·말 단계", {"ko", "ja", "hi", "de", "fr", "es", "ru"}),
             ("명사의 격변화", {"de", "ru", "grc", "ar"}), ("한자·표의문자", {"zh", "ja", "ko"}), ("문어·구어 큰 차이", {"ar", "zh"}), ("고정 농담 형식(틀)", {"en", "de", "ru", "es", "fr", "zh"})]
    head = "<tr><th></th>" + "".join(f'<th><a href="{l["code"]}.html">{emblem(l, "xs")}<span>{esc(l["name"][:4])}</span></a></th>' for l in langs) + "</tr>"
    trs = "".join(f"<tr><th>{esc(n)}</th>" + "".join(f'<td>{"●" if l["code"] in s else ""}</td>' for l in langs) + "</tr>" for n, s in feats)
    body = f'''<section class="section"><div class="wrap narrow"><div class="kicker-s"><a href="index.html">세계 언어의 웃음</a></div><h2>같은 구조, 다른 언어</h2>
<p class="sub">{len(allex)}개 예시를 구조별로 다시 묶었습니다. 카드를 누르면 그 예시의 해부로 갑니다.</p>
<figure class="figbox"><figcaption>언어별 평균 번역 생존도 (5점 만점, 이 페이지의 예시 기준)</figcaption>{bar_chart(lang_rows)}
<p>말장난이 많은 언어일수록 낮게 나온다. 언어의 '웃김'이 아니라, 고른 예시가 소리에 기대는 정도를 보여 주는 그림이다.</p></figure>
<figure class="figbox"><figcaption>대표 기법별 평균 번역 생존도</figcaption>{bar_chart(pat_rows)}
<p>소리에 기대는 기법(음운 말장난)은 거의 살아남지 못하고, 논리·상황·인물에 기대는 기법(관점 전환, 귀류법, 집착)은 거의 그대로 건너간다. 연구소 프로젝트 P07 '언어별 번역 생존율'의 질문과 같다.</p></figure>
<h2 class="sec">언어 구조 한눈에</h2><div class="scroll"><table class="fmatrix">{head}{trs}</table></div><p class="sub">● 해당 특징이 뚜렷함. 정도의 차이는 단순화했습니다.</p>
{''.join(blocks)}</div></section>'''
    (d / "compare.html").write_text(page("같은 구조, 다른 언어 — 웃음학", body, 1), encoding="utf-8")


def search_items(langs):
    out = []
    for l in langs:
        out.append(["언어", f"{l['name']} {l['native']}", l["tagline"], f"languages/{l['code']}.html", l["code"]])
        for e in l["examples"]:
            out.append(["언어 예시", f"{l['name']} · {e['title']}", e["original"].strip().splitlines()[0][:90] + " / " + e.get("translation", "")[:60], f"languages/{l['code']}.html#{e['id']}", e["id"]])
    return out
