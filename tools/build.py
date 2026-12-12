#!/usr/bin/env python3
"""웃음학 정적 사이트 생성기.

입력:  data/sheets.json (구글 시트 '웃음학' 내보내기), content/chapters/*.md, content/volumes.json
출력:  site/  (GitHub Pages 배포 폴더)
"""
import html, json, os, re, shutil, sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
import labdb  # noqa: E402
import langs as langmod  # noqa: E402
import art  # noqa: E402
LANGS = langmod.load()

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
SHEETS = json.loads((ROOT / "data/sheets.json").read_text(encoding="utf-8"))
VOLMETA = json.loads((ROOT / "content/volumes.json").read_text(encoding="utf-8"))
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700&display=swap">'
         '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">')
esc = html.escape
MD = markdown.Markdown(extensions=["extra", "sane_lists"])


def md(text):
    MD.reset()
    return MD.convert(text.strip())


def page(title, body, depth=0, extra_head="", desc="웃음학 — 웃음·유머·놀이를 사례로 읽는 열두 권의 책"):
    up = "../" * depth
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
{FONTS}<link rel="stylesheet" href="{up}assets/style.css">{extra_head}
<script>try{{var t=localStorage.getItem('gl-theme');if(t)document.documentElement.classList.add(t);var f=localStorage.getItem('gl-fs');if(f)document.documentElement.style.setProperty('--fs',f)}}catch(e){{}}</script>
</head><body>
<header class="top"><div class="wrap"><a class="brand" href="{up}index.html"><span class="mark">笑</span>웃음학<small>GELOTOLOGY</small></a>
<nav class="nav"><a href="{up}volumes/index.html">전집</a><a href="{up}book/index.html">책으로</a><a href="{up}languages/index.html">세계 언어</a><a href="{up}cases/index.html">사례</a><a href="{up}lab/index.html">탐험</a><a href="{up}search.html">검색</a><a href="{up}me.html">나의 서재</a></nav>
<div class="tools"><button type="button" id="fsDn" aria-label="글자 작게">가−</button><button type="button" id="fsUp" aria-label="글자 크게">가+</button><button type="button" id="thBtn" aria-label="테마 바꾸기">테마</button></div></div></header>
{body}
<footer class="foot"><div class="wrap">웃음학 · 원 설계: 구글 시트 「웃음학」 · 본문은 확인된 사실과 해석을 구분해 썼습니다. 수치·인용은 출처를 확인한 것만 실었고, 확인하지 못한 것은 '미확인'으로 표시했습니다.</div></footer>
<script src="{up}assets/site.js"></script>
</body></html>"""


# ---------- 장 원고 파싱 ----------
def parse_chapter(path):
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        body = raw[m.end():]
    secs = {}
    for part in re.split(r"^=== ", body, flags=re.M):
        part = part.strip()
        if not part:
            continue
        name, _, txt = part.partition("\n")
        secs[name.strip()] = txt.strip()
    return meta, secs


def load_chapters():
    rows = SHEETS["학문12_전집180장"][1:]
    chapters = []
    for r in rows:
        cid, vol, topic, links, order, spec = r[0], r[1], r[2], r[3], r[4], r[5]
        f = ROOT / "content/chapters" / f"{cid}.md"
        meta, secs = parse_chapter(f) if f.exists() else ({}, {})
        chapters.append(dict(id=cid, vol=cid[:3], volname=vol, topic=topic, links=links, order=order,
                             title=meta.get("title", topic), lede=meta.get("lede", ""),
                             orig=secs.get("원본", ""), read=secs.get("읽기모드", ""),
                             keys=secs.get("핵심", ""), refs=secs.get("참고", ""),
                             written=bool(secs.get("원본"))))
    return chapters


# ---------- 홈 / 전집 / 장 ----------
COVERS = ["#b4532a", "#2f5d62", "#7a4b8c", "#8a6d1f", "#3d6b3a", "#a33b4f", "#2c4a7a", "#6b4a2f", "#4f6d6b", "#94502e", "#3f3f6e", "#5c6b2a"]

EXPLORE = [
    ("languages/index.html", "세계 언어의 웃음", "{langs}개 언어, 예시 {lex}개 — 원문·발음·낱말 풀이·갈림길 그림으로 해부.", "languages"),
    ("cases/index.html", "사례 해부실", "실제 웃음 사례 {cases}건을 18개 측면으로 쪼갠 기록. 먼저 '왜 웃긴가' 추리해 보기.", "cases"),
    ("curiosity.html", "호기심 탐험", "180개의 질문 카드. 궁금한 것부터 뽑아 읽기.", "curiosity"),
    ("theories/index.html", "이론과 기술", "이론 {theories}개와 웃음 기술 {patterns}개, 그리고 이론을 흔드는 반례.", "theories"),
    ("people/index.html", "인류를 웃긴 사람들", "10개 언어 × 13개 십 년, {slots}명의 웃음 창작자 지도.", "people"),
    ("concepts/index.html", "개념 사전", "웃음·유머·놀이… {concepts}개 개념을 여덟 렌즈로.", "concepts"),
    ("hypotheses/index.html", "가설 실험실", "아직 답이 없는 질문 {hyps}개와 그 반증 조건.", "hypotheses"),
    ("divisions/index.html", "학문 지도", "12개 본부 · 36개 분과 · 15개 연구 프로젝트.", "divisions"),
    ("library/index.html", "문헌함", "논문·영상·사료 {sources}건, 읽은 깊이별 표시.", "library"),
    ("reports/index.html", "연구 보고서", "논문 정밀 분석과 분과 연구서 {docs}편.", "reports"),
    ("academy/index.html", "학습실", "교재와 구술시험.", "academy"),
]


def explore_cards(up=""):
    n = dict(cases=len(labdb.CASES), theories=len(labdb.THEORIES), patterns=len(labdb.PATTERNS), slots=len(labdb.SLOTS),
             concepts=len(labdb.CONCEPTS), hyps=len(labdb.HYPS), sources=len(labdb.SOURCES), docs=len(labdb.DOCS),
             langs=len(LANGS), lex=sum(len(l["examples"]) for l in LANGS))
    return "".join(f'<a class="feat" href="{up}{h}">{art.icon(ic)}<h3>{esc(t)}</h3><p>{esc(d.format(**n))}</p></a>' for h, t, d, ic in EXPLORE)


def build_home(chs):
    cards = []
    for i, (vid, vm) in enumerate(VOLMETA.items()):
        vc = [c for c in chs if c["vol"] == vid]
        cards.append(f'<a class="cover" href="volumes/{vid}.html" style="--c:{COVERS[i]}" data-vol="{vid}" data-n="{len(vc)}">{art.vol_motif(i)}<div class="no">제{int(vid[1:])}권</div>'
                     f'<h3>{esc(vm["name"])}</h3><p>{esc(vm["blurb"])}</p><div class="prog"><i></i></div><div class="meta">{len(vc)}장 <span class="pr"></span></div></a>')
    intro = md((ROOT / "content/intro.md").read_text(encoding="utf-8"))
    picks = [dict(id=c["case_id"], t=c["title"], s=c["summary"] or "") for c in labdb.CASES if c.get("summary")]
    qs = [dict(id=c["id"], t=c["title"], l=c["lede"]) for c in chs if c["lede"]]
    lcards = "".join(f'<a class="lpill" href="languages/{l["code"]}.html" style="--c:{l["color"]}">{langmod.emblem(l, "sm")}<span>{esc(l["name"])}</span></a>' for l in LANGS)
    lex = sum(len(l["examples"]) for l in LANGS)
    body = f"""<section class="hero home-hero"><div class="wrap hh"><div class="hh-text"><div class="kicker-s">열두 권 · 백팔십 장 · 열한 개 언어</div><h1>사람은 왜,<br>무엇에,<br>어떻게 웃는가</h1>
<p class="lede">아기의 첫 웃음에서 쥐의 초음파, 판소리 마당과 AI의 농담까지. 웃음을 하나의 학문으로 읽는 책과, 그 뒤를 받치는 연구소 데이터.</p>
<div class="cta"><a class="btn solid" href="ch/V01-C01.html">1장부터 읽기</a><a class="btn" href="book/index.html">책 모드</a><a class="btn" href="languages/index.html">세계 언어의 웃음</a><a class="btn" href="assets/gelotology-book.pdf" download="웃음학.pdf">PDF 한 권 (1,132쪽)</a></div>
<div id="resume" class="resume" hidden></div></div>
<figure class="hh-art">{art.laugh_cloud()}<figcaption>세계 열 개 언어에서 웃음소리를 글로 쓰는 법</figcaption></figure></div></section>
<section class="stats"><div class="wrap"><div><b>180</b>장</div><div><b>{len(LANGS)}</b>언어 · {lex}예시</div><div><b>{len(labdb.CASES)}</b>사례</div><div><b>{len(labdb.SOURCES)}</b>문헌</div><div><b>{len(labdb.THEORIES)}</b>이론</div><div><b>{len(labdb.SLOTS)}</b>창작자</div></div></section>
<section class="section"><div class="wrap today"><div class="tcard" id="tCase"><div class="kicker-s">오늘의 사례</div><h3></h3><p></p><a>해부 보기 →</a></div>
<div class="tcard" id="tQ"><div class="kicker-s">오늘의 질문</div><h3></h3><p></p><a>읽으러 가기 →</a></div></div></section>
<section class="section" style="padding-top:0"><div class="wrap"><div class="sh"><span class="sn">01</span><div><h2>열두 권</h2><p class="sub">각 권 15장. 모든 장은 원본 · 읽기모드 · 🔬깊게 세 겹으로 읽을 수 있습니다. 막대는 내가 읽은 만큼 찹니다.</p></div></div>
<div class="covers">{''.join(cards)}</div></div></section>
<section class="section band"><div class="wrap"><div class="sh"><span class="sn">02</span><div><h2>세계 언어의 웃음</h2><p class="sub">같은 웃음, 다른 문법. 원문과 발음, 낱말 풀이, 한 낱말이 두 뜻으로 갈라지는 그림으로 {lex}개 예시를 해부했습니다.</p></div></div>
<div class="lpills">{lcards}</div><p style="margin-top:18px"><a class="btn" href="languages/compare.html">같은 구조, 다른 언어 — 비교표</a></p></div></section>
<section class="section"><div class="wrap"><div class="sh"><span class="sn">03</span><div><h2>탐험</h2><p class="sub">책 밖으로 나가 원자료를 직접 만져 보는 곳.</p></div></div><div class="feats">{explore_cards()}</div></div></section>
<section class="section" style="padding-top:0"><div class="wrap"><div class="sh"><span class="sn">04</span><div><h2>이 책을 읽는 법</h2></div></div><div class="prose" style="margin:0;max-width:40em">{intro}</div></div></section>
<script>window.GL_TODAY={json.dumps(dict(c=picks, q=qs), ensure_ascii=False)};</script>"""
    (OUT / "index.html").write_text(page("웃음학", body), encoding="utf-8")


def build_explore_pages(chs, links):
    # 검색
    (OUT / "assets/search.json").write_text(json.dumps(labdb.search_index(chs) + langmod.search_items(LANGS), ensure_ascii=False), encoding="utf-8")
    (OUT / "assets/chapters.json").write_text(json.dumps(
        [dict(id=c["id"], t=c["title"], v=c["vol"], vn=VOLMETA[c["vol"]]["name"]) for c in chs], ensure_ascii=False), encoding="utf-8")
    body = """<section class="section"><div class="wrap narrow"><h2>통합 검색</h2>
<p class="sub">180장, 사례, 이론·기술, 개념, 가설, 문헌, 분과, 인물, 보고서를 한 번에 찾습니다.</p>
<input class="filter big" id="sq" placeholder="예: 간지럼, 채플린, 우월 이론, 판소리, Provine" autofocus>
<div class="chips" id="sk"></div><div id="sr" class="sres"></div></div></section>"""
    (OUT / "search.html").write_text(page("검색 — 웃음학", body), encoding="utf-8")
    # 호기심 탐험
    cards = []
    for i, (vid, vm) in enumerate(VOLMETA.items()):
        for c in [c for c in chs if c["vol"] == vid]:
            q = c["lede"] or c["topic"]
            cards.append(f'<a class="qcard fitem" href="ch/{c["id"]}.html" style="--c:{COVERS[i]}" data-v="{vid}"><span class="qv">{int(vid[1:])}권</span>'
                         f'<b>{esc(c["title"])}</b><span>{esc(q)}</span></a>')
    vchips = '<div class="chips" id="qv"><button class="chip on" data-v="">전체</button>' + "".join(
        f'<button class="chip" data-v="{vid}">{int(vid[1:])} {esc(vm["name"])}</button>' for vid, vm in VOLMETA.items()) + "</div>"
    body = f"""<section class="section"><div class="wrap"><h2>호기심 탐험</h2>
<p class="sub">목차 대신 질문으로 들어가기. 끌리는 카드를 누르면 그 장이 열립니다. <button class="btn sm" id="shuf">🎲 섞기</button> <button class="btn sm" id="rnd">아무거나 하나</button></p>
<input class="filter" id="q" placeholder="질문 속 낱말로 찾기">{vchips}<div class="qgrid" id="qg">{''.join(cards)}</div></div></section>
<script>(function(){{var g=document.getElementById('qg'),v='',q=document.getElementById('q');function run(){{var t=q.value.trim();[].forEach.call(g.children,function(e){{e.style.display=(!v||e.dataset.v===v)&&(!t||e.textContent.indexOf(t)>-1)?'':'none'}})}}
document.getElementById('qv').onclick=function(e){{var b=e.target.closest('.chip');if(!b)return;[].forEach.call(this.children,function(x){{x.classList.remove('on')}});b.classList.add('on');v=b.dataset.v;run()}};q.oninput=run;
document.getElementById('shuf').onclick=function(){{var a=[].slice.call(g.children);for(var i=a.length-1;i>0;i--){{var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t}}a.forEach(function(e){{g.appendChild(e)}})}};
document.getElementById('rnd').onclick=function(){{var a=[].filter.call(g.children,function(e){{return e.style.display!=='none'}});location.href=a[Math.floor(Math.random()*a.length)].href}};}})();</script>"""
    (OUT / "curiosity.html").write_text(page("호기심 탐험 — 웃음학", body), encoding="utf-8")
    # 나의 서재
    body = """<section class="section"><div class="wrap narrow"><h2>나의 서재</h2>
<p class="sub">책갈피, 읽은 장, 메모는 이 기기의 브라우저에만 저장됩니다(서버로 가지 않음). 폴드와 오닉스처럼 기기가 다르면 서재도 따로입니다.</p>
<div id="me"></div>
<h3 class="sec">옮기기</h3><p class="sub">다른 기기로 옮기려면 아래 '내보내기'로 받은 글을 그 기기의 '가져오기' 칸에 붙여 넣으세요.</p>
<p><button class="btn sm" id="exp">내보내기</button> <button class="btn sm" id="imp">가져오기</button> <button class="btn sm" id="clr">모두 지우기</button></p>
<textarea id="io" class="memo" rows="4" placeholder="여기에 내보낸 글이 나오거나, 가져올 글을 붙여 넣습니다"></textarea></div></section>"""
    (OUT / "me.html").write_text(page("나의 서재 — 웃음학", body), encoding="utf-8")


def build_volumes(chs):
    (OUT / "volumes").mkdir(exist_ok=True)
    items = []
    for vid, vm in VOLMETA.items():
        vc = [c for c in chs if c["vol"] == vid]
        lis = "".join(f'<li><a href="../ch/{c["id"]}.html"><span class="n">{c["id"]}</span><span class="t">{esc(c["title"])}</span>'
                      f'<span class="s">{"" if c["written"] else "집필 예정"}</span></a></li>' for c in vc)
        intro = md(vm.get("intro", ""))
        vi = list(VOLMETA).index(vid)
        body = f"""<div class="vhero" style="--c:{COVERS[vi]}"><div class="wrap">{art.vol_motif(vi)}<div><div class="kicker">제{int(vid[1:])}권</div><h1>{esc(vm["name"])}</h1><p class="lede">{esc(vm["blurb"])}</p></div></div></div><div style="height:28px"></div>
<div class="prose" style="padding:0 20px">{intro}</div>
<div class="wrap" style="max-width:calc(var(--measure) + 40px);padding-top:10px"><p><a class="btn" href="../book/index.html#{vid}">이 권을 책 모드로 읽기</a></p><ul class="toc">{lis}</ul></div>"""
        (OUT / "volumes" / f"{vid}.html").write_text(page(f"제{int(vid[1:])}권 {vm['name']} — 웃음학", body, 1), encoding="utf-8")
        items.append(f'<a class="vol" href="{vid}.html"><div class="no">제{int(vid[1:])}권</div><h3>{esc(vm["name"])}</h3><p>{esc(vm["blurb"])}</p>'
                     f'<div class="meta">{len(vc)}장</div></a>')
    body = f'<section class="section"><div class="wrap"><h2>전집 목차</h2><p class="sub">12권 180장</p><div class="grid">{"".join(items)}</div></div></section>'
    (OUT / "volumes/index.html").write_text(page("전집 목차 — 웃음학", body, 1), encoding="utf-8")


MODE_JS = """<script>
(function(){var tabs=document.querySelectorAll('.tab[data-m]'),panes=document.querySelectorAll('.pane');
function set(m){tabs.forEach(function(t){t.setAttribute('aria-selected',t.dataset.m===m)});panes.forEach(function(p){p.classList.toggle('on',p.dataset.m===m)});if(m!=='deep'){try{localStorage.setItem('gl-mode',m)}catch(e){}}}
tabs.forEach(function(t){t.onclick=function(){set(t.dataset.m);history.replaceState(null,'','#'+t.dataset.m)}});
var h=location.hash.slice(1),s=null;try{s=localStorage.getItem('gl-mode')}catch(e){}
set(h==='read'||h==='orig'||h==='deep'?h:(s||'orig'));
var r=document.documentElement,b=document.getElementById('fsBtn');
function fs(){return document.fullscreenElement||document.webkitFullscreenElement}
if(!(r.requestFullscreen||r.webkitRequestFullscreen))b.hidden=true;
b.onclick=function(){if(fs()){(document.exitFullscreen||document.webkitExitFullscreen).call(document)}else{(r.requestFullscreen||r.webkitRequestFullscreen).call(r)}};
document.addEventListener('fullscreenchange',function(){b.textContent=fs()?'⛶ 끄기':'⛶ 전체화면'});})();
</script>"""


def keypoints(c):
    if not c["keys"]:
        return ""
    return f'<div class="keypoints"><h4>이 장의 핵심</h4>{md(c["keys"])}</div>'


def build_chapters(chs, links):
    (OUT / "ch").mkdir(exist_ok=True)
    by_id = {c["id"]: c for c in chs}
    for i, c in enumerate(chs):
        prev_c = chs[i - 1] if i > 0 else None
        next_c = chs[i + 1] if i + 1 < len(chs) else None
        vm = VOLMETA[c["vol"]]
        if c["written"]:
            orig = f'<div class="prose">{labdb.linkify(md(c["orig"]), "../")}</div>'
            read = f'{keypoints(c)}<div class="prose">{labdb.linkify(md(c["read"] or c["orig"]), "../")}</div>'
        else:
            spec = esc(SHEETS["학문12_전집180장"][i + 1][5])
            orig = read = f'<div class="prose"><p class="note">이 장은 아직 집필 전입니다.</p><p class="note">집필 명세: {spec}</p></div>'
        deep = labdb.deep_section(c, links, by_id)
        refs = f'<div class="refs"><h4>참고 문헌·출처</h4>{md(c["refs"])}</div>' if c["refs"] else ""
        pager = '<nav class="pager">'
        pager += (f'<a href="{prev_c["id"]}.html"><small>이전 장</small>{esc(prev_c["title"])}</a>' if prev_c else "<span></span>")
        pager += (f'<a class="next" href="{next_c["id"]}.html"><small>다음 장</small>{esc(next_c["title"])}</a>' if next_c else "<span></span>")
        pager += "</nav>"
        gl = " ".join(f'<a href="../divisions/index.html#{g}">{g}</a>' for g in re.findall(r"G\d{2}", c["links"] or ""))
        body = f"""<div class="chap-head" style="padding:0 20px" data-ch="{c['id']}" data-title="{esc(c['title'])}"><div class="kicker"><a href="../volumes/{c['vol']}.html">제{int(c['vol'][1:])}권 {esc(vm['name'])}</a> · {c['id']}</div>
<div class="chmotif" style="--c:{COVERS[list(VOLMETA).index(c['vol'])]}">{art.vol_motif(list(VOLMETA).index(c['vol']))}</div><h1>{esc(c['title'])}</h1>{f'<p class="lede">{esc(c["lede"])}</p>' if c['lede'] else ''}
<div class="tags">연결 분과 {gl or esc(c['links'])}</div>
<div class="mine"><button type="button" class="mbtn" id="bmBtn">☆ 책갈피</button><button type="button" class="mbtn" id="rdBtn">○ 읽음 표시</button></div></div>
<div class="modebar"><div class="wrap"><button class="tab" data-m="orig" aria-selected="true">원본</button><button class="tab" data-m="read">읽기모드</button><button class="tab" data-m="deep">🔬 깊게</button><span class="spacer"></span><button class="tab" id="fsBtn" type="button">⛶ 전체화면</button><a href="../book/index.html#{c['id']}">책으로</a></div></div>
<div class="pane on" data-m="orig">{orig}</div><div class="pane readmode" data-m="read">{read}</div><div class="pane" data-m="deep">{deep}</div>
{refs}<div class="memo-box"><h4>나의 메모</h4><textarea class="memo" id="memo" rows="4" placeholder="이 장을 읽으며 떠오른 생각, 내 경험, 반례… (이 기기에만 저장)"></textarea><small id="memoSt"></small></div>
{pager}{MODE_JS}"""
        (OUT / "ch" / f"{c['id']}.html").write_text(page(f"{c['title']} — 웃음학", body, 1, desc=c["lede"] or c["topic"]), encoding="utf-8")


# ---------- 책 모드 데이터 ----------
def build_book_data(chs):
    d = OUT / "book" / "data"
    d.mkdir(parents=True, exist_ok=True)
    index = []
    for vid, vm in VOLMETA.items():
        vc = [c for c in chs if c["vol"] == vid]
        index.append(dict(id=vid, name=vm["name"], chapters=[dict(id=c["id"], title=c["title"], written=c["written"]) for c in vc]))
        payload = dict(id=vid, name=vm["name"], blurb=vm["blurb"], chapters=[
            dict(id=c["id"], title=c["title"], lede=c["lede"],
                 orig=labdb.linkify(md(c["orig"]), "../") if c["written"] else "<p>(집필 예정)</p>",
                 read=(keypoints(c) + md(c["read"] or c["orig"])) if c["written"] else "<p>(집필 예정)</p>")
            for c in vc])
        (d / f"{vid}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    (d / "index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")


# ---------- 연구 자료실 ----------
def slug(name):
    m = re.match(r"(학문\d+|학문_시작|최종본)", name)
    return {"최종본": "final", "학문_시작": "start"}.get(name, "s" + re.sub(r"\D", "", name.split("_")[0]))


LAB_DESC = {
    "최종본": "연구소 구축을 위한 최종 실행 명세(개발·운영 지시). 단계별로 묶었습니다.",
    "학문_시작": "학문 설계 시트 전체의 안내판.",
}


def build_lab():
    d = OUT / "lab"
    d.mkdir(exist_ok=True)
    links = []
    for name, rows in SHEETS.items():
        if not rows:
            continue
        hdr, data = rows[0], rows[1:]
        sl = slug(name)
        big = len(data) > 200
        if big:
            th = "".join(f"<th>{esc(h)}</th>" for h in hdr)
            trs = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in data)
            content = f'<div class="scroll"><table class="lab" id="t"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'
            js = "<script>document.getElementById('f').oninput=function(e){var q=e.target.value.trim();document.querySelectorAll('#t tbody tr').forEach(function(r){r.style.display=!q||r.textContent.indexOf(q)>-1?'':'none'})}</script>"
        else:
            cards = []
            for r in data:
                title = " · ".join(x for x in r[:2] if x)
                dl = "".join(f"<dt>{esc(h)}</dt><dd>{esc(v)}</dd>" for h, v in zip(hdr[2:], r[2:]) if v.strip())
                cards.append(f'<div class="lab-card"><div class="hd">{esc(title)}</div><dl>{dl}</dl></div>')
            content = f'<div class="lab-cards" id="t">{"".join(cards)}</div>'
            js = "<script>document.getElementById('f').oninput=function(e){var q=e.target.value.trim();document.querySelectorAll('#t .lab-card').forEach(function(r){r.style.display=!q||r.textContent.indexOf(q)>-1?'':'none'})}</script>"
        body = f"""<section class="section"><div class="wrap"><p><a href="index.html">← 연구 자료실</a></p><h2>{esc(name)}</h2>
<p class="sub">{esc(LAB_DESC.get(name, ''))} {len(data)}행 · 원본 시트 그대로</p>
<input class="filter" id="f" placeholder="이 표에서 찾기">{content}</div></section>{js}"""
        (d / f"{sl}.html").write_text(page(f"{name} — 웃음학 자료실", body, 1), encoding="utf-8")
        links.append(f'<a class="vol" href="{sl}.html"><div class="no">{esc(name.split("_")[0])}</div><h3>{esc(name.split("_",1)[-1] if "_" in name else name)}</h3><div class="meta">{len(data)}행</div></a>')
    body = f"""<section class="section"><div class="wrap"><h2>탐험</h2>
<p class="sub">이 책 뒤에 있는 원자료. 연구소 데이터베이스(릴리스 {esc(labdb.LAB["release_id"])}, {esc(labdb.LAB["generated_at"][:10])})와 책의 설계 시트를 읽기 좋게 옮겼습니다.</p>
<div class="feats">{explore_cards("../")}</div>
<h2 class="sec" style="margin-top:44px">설계 시트 「웃음학」 24개 탭</h2><p class="sub">이 책의 목차와 집필 명세가 나온 원본 시트. 내용은 원본 그대로입니다.</p>
<div class="grid">{''.join(links)}</div></div></section>"""
    (d / "index.html").write_text(page("탐험 — 웃음학", body, 1), encoding="utf-8")


def build_about():
    body = f'<div class="chap-head" style="padding:0 20px"><div class="kicker">안내</div><h1>이 책에 대하여</h1></div><div class="prose" style="padding:0 20px 40px">{md((ROOT/"content/about.md").read_text(encoding="utf-8"))}</div>'
    (OUT / "about.html").write_text(page("이 책에 대하여 — 웃음학", body), encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    shutil.copytree(ROOT / "book", OUT / "book")
    (OUT / ".nojekyll").write_text("")
    chs = load_chapters()
    links = labdb.build_links(chs)
    build_home(chs)
    build_volumes(chs)
    build_chapters(chs, links)
    labdb.build_all(OUT, page, chs, links)
    langmod.build(OUT, page, LANGS)
    build_explore_pages(chs, links)
    build_book_data(chs)
    build_lab()
    build_about()
    print(f"built: {sum(c['written'] for c in chs)}/{len(chs)} chapters written")


if __name__ == "__main__":
    main()
