#!/usr/bin/env python3
"""웃음학 정적 사이트 생성기.

입력:  data/sheets.json (구글 시트 '웃음학' 내보내기), content/chapters/*.md, content/volumes.json
출력:  site/  (GitHub Pages 배포 폴더)
"""
import html, json, os, re, shutil, sys
from pathlib import Path

import markdown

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
</head><body>
<header class="top"><div class="wrap"><a class="brand" href="{up}index.html">웃음학<small>GELOTOLOGY</small></a>
<nav class="nav"><a href="{up}volumes/index.html">전집</a><a href="{up}book/index.html">책으로 읽기</a><a href="{up}lab/index.html">연구 자료실</a><a href="{up}about.html">이 책에 대하여</a></nav></div></header>
{body}
<footer class="foot"><div class="wrap">웃음학 · 원 설계: 구글 시트 「웃음학」 · 본문은 확인된 사실과 해석을 구분해 썼습니다. 수치·인용은 출처를 확인한 것만 실었고, 확인하지 못한 것은 '미확인'으로 표시했습니다.</div></footer>
<script>try{{var t=localStorage.getItem('gl-theme');if(t)document.documentElement.classList.add(t)}}catch(e){{}}</script>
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
def build_home(chs):
    written = sum(c["written"] for c in chs)
    cards = []
    for vid, vm in VOLMETA.items():
        vc = [c for c in chs if c["vol"] == vid]
        w = sum(c["written"] for c in vc)
        cards.append(f'<a class="vol" href="volumes/{vid}.html"><div class="no">제{int(vid[1:])}권</div>'
                     f'<h3>{esc(vm["name"])}</h3><p>{esc(vm["blurb"])}</p><div class="meta">{len(vc)}장 · 집필 {w}장</div></a>')
    intro = md((ROOT / "content/intro.md").read_text(encoding="utf-8"))
    body = f"""<section class="hero"><div class="wrap"><h1>웃음학<br>사람은 왜, 무엇에, 어떻게 웃는가</h1>
<p class="lede">아기의 첫 웃음에서 쥐의 초음파, 판소리 마당과 AI의 농담까지. 웃음을 하나의 학문으로 읽는 열두 권, 백팔십 장.</p>
<div class="cta"><a class="btn solid" href="ch/V01-C01.html">1장부터 읽기</a><a class="btn" href="book/index.html">책 모드로 읽기</a><a class="btn" href="lab/index.html">연구 자료실</a></div>
<p class="status" style="margin-top:18px">현재 {written}/{len(chs)}장 집필</p></div></section>
<section class="section"><div class="wrap"><div class="prose" style="margin:0;max-width:40em">{intro}</div></div></section>
<section class="section" style="padding-top:0"><div class="wrap"><h2>열두 권</h2><p class="sub">각 권은 15장입니다. 모든 장은 원본과 읽기모드 두 가지로 읽을 수 있습니다.</p>
<div class="grid">{''.join(cards)}</div></div></section>"""
    (OUT / "index.html").write_text(page("웃음학", body), encoding="utf-8")


def build_volumes(chs):
    (OUT / "volumes").mkdir(exist_ok=True)
    items = []
    for vid, vm in VOLMETA.items():
        vc = [c for c in chs if c["vol"] == vid]
        lis = "".join(f'<li><a href="../ch/{c["id"]}.html"><span class="n">{c["id"]}</span><span class="t">{esc(c["title"])}</span>'
                      f'<span class="s">{"" if c["written"] else "집필 예정"}</span></a></li>' for c in vc)
        intro = md(vm.get("intro", ""))
        body = f"""<div class="chap-head" style="padding:0 20px"><div class="kicker">제{int(vid[1:])}권</div><h1>{esc(vm["name"])}</h1><p class="lede">{esc(vm["blurb"])}</p></div>
<div class="prose" style="padding:0 20px">{intro}</div>
<div class="wrap" style="max-width:calc(var(--measure) + 40px);padding-top:10px"><p><a class="btn" href="../book/index.html#{vid}">이 권을 책 모드로 읽기</a></p><ul class="toc">{lis}</ul></div>"""
        (OUT / "volumes" / f"{vid}.html").write_text(page(f"제{int(vid[1:])}권 {vm['name']} — 웃음학", body, 1), encoding="utf-8")
        items.append(f'<a class="vol" href="{vid}.html"><div class="no">제{int(vid[1:])}권</div><h3>{esc(vm["name"])}</h3><p>{esc(vm["blurb"])}</p>'
                     f'<div class="meta">{len(vc)}장</div></a>')
    body = f'<section class="section"><div class="wrap"><h2>전집 목차</h2><p class="sub">12권 180장</p><div class="grid">{"".join(items)}</div></div></section>'
    (OUT / "volumes/index.html").write_text(page("전집 목차 — 웃음학", body, 1), encoding="utf-8")


MODE_JS = """<script>
(function(){var tabs=document.querySelectorAll('.tab'),panes=document.querySelectorAll('.pane');
function set(m){tabs.forEach(function(t){t.setAttribute('aria-selected',t.dataset.m===m)});panes.forEach(function(p){p.classList.toggle('on',p.dataset.m===m)});try{localStorage.setItem('gl-mode',m)}catch(e){}}
tabs.forEach(function(t){t.onclick=function(){set(t.dataset.m);history.replaceState(null,'','#'+t.dataset.m)}});
var h=location.hash.slice(1),s=null;try{s=localStorage.getItem('gl-mode')}catch(e){}
set(h==='read'||h==='orig'?h:(s||'orig'));
var r=document.documentElement,b=document.getElementById('fsBtn');
function fs(){return document.fullscreenElement||document.webkitFullscreenElement}
if(!(r.requestFullscreen||r.webkitRequestFullscreen))b.hidden=true;
b.onclick=function(){if(fs()){(document.exitFullscreen||document.webkitExitFullscreen).call(document)}else{(r.requestFullscreen||r.webkitRequestFullscreen).call(r)}};
document.addEventListener('fullscreenchange',function(){b.textContent=fs()?'⛶ 전체화면 끄기':'⛶ 전체화면'});})();
</script>"""


def keypoints(c):
    if not c["keys"]:
        return ""
    return f'<div class="keypoints"><h4>이 장의 핵심</h4>{md(c["keys"])}</div>'


def build_chapters(chs):
    (OUT / "ch").mkdir(exist_ok=True)
    for i, c in enumerate(chs):
        prev_c = chs[i - 1] if i > 0 else None
        next_c = chs[i + 1] if i + 1 < len(chs) else None
        vm = VOLMETA[c["vol"]]
        if c["written"]:
            orig = f'<div class="prose">{md(c["orig"])}</div>'
            read = f'{keypoints(c)}<div class="prose">{md(c["read"] or c["orig"])}</div>'
        else:
            spec = esc(SHEETS["학문12_전집180장"][i + 1][5])
            orig = read = f'<div class="prose"><p class="note">이 장은 아직 집필 전입니다.</p><p class="note">집필 명세: {spec}</p></div>'
        refs = f'<div class="refs"><h4>참고 문헌·출처</h4>{md(c["refs"])}</div>' if c["refs"] else ""
        pager = '<nav class="pager">'
        pager += (f'<a href="{prev_c["id"]}.html"><small>이전 장</small>{esc(prev_c["title"])}</a>' if prev_c else "<span></span>")
        pager += (f'<a class="next" href="{next_c["id"]}.html"><small>다음 장</small>{esc(next_c["title"])}</a>' if next_c else "<span></span>")
        pager += "</nav>"
        body = f"""<div class="chap-head" style="padding:0 20px"><div class="kicker"><a href="../volumes/{c['vol']}.html">제{int(c['vol'][1:])}권 {esc(vm['name'])}</a> · {c['id']}</div>
<h1>{esc(c['title'])}</h1>{f'<p class="lede">{esc(c["lede"])}</p>' if c['lede'] else ''}
<div class="tags">연결 분과 {esc(c['links'])}</div></div>
<div class="modebar"><div class="wrap"><button class="tab" data-m="orig" aria-selected="true">원본</button><button class="tab" data-m="read">읽기모드</button><span class="spacer"></span><button class="tab" id="fsBtn" type="button">⛶ 전체화면</button><a href="../book/index.html#{c['id']}">책으로</a></div></div>
<div class="pane on" data-m="orig">{orig}</div><div class="pane readmode" data-m="read">{read}</div>
{refs}{pager}{MODE_JS}"""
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
                 orig=md(c["orig"]) if c["written"] else "<p>(집필 예정)</p>",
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
    body = f"""<section class="section"><div class="wrap"><h2>연구 자료실</h2>
<p class="sub">이 책의 설계도인 구글 시트 「웃음학」의 24개 탭을 읽기 좋게 옮겼습니다. 내용은 원본 그대로입니다.</p>
<div class="grid">{''.join(links)}</div></div></section>"""
    (d / "index.html").write_text(page("연구 자료실 — 웃음학", body, 1), encoding="utf-8")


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
    build_home(chs)
    build_volumes(chs)
    build_chapters(chs)
    build_book_data(chs)
    build_lab()
    build_about()
    print(f"built: {sum(c['written'] for c in chs)}/{len(chs)} chapters written")


if __name__ == "__main__":
    main()
