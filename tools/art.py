"""사이트 그림 — 손으로 그린 SVG (사진 대신, 테마 색을 따라간다)."""
import html

esc = html.escape

# 각 언어에서 웃음소리를 글로 쓰는 법
LAUGHS = [
    ("ㅋㅋㅋ", "한국어", "키읔을 반복 (크크크)", "ko"),
    ("haha · lol", "영어", "lol = laughing out loud", "en"),
    ("www · (笑)", "일본어", "笑(warai)의 w", "ja"),
    ("哈哈哈 · 233", "중국어", "233 = 웃는 이모티콘 번호에서", "zh"),
    ("mdr", "프랑스어", "mort de rire (웃겨 죽겠다)", "fr"),
    ("jajaja", "스페인어", "j = [h] 소리", "es"),
    ("ахаха · )))", "러시아어", "괄호 = 웃는 입", "ru"),
    ("ههههه", "아랍어", "h(ه) 반복", "ar"),
    ("हाहाहा", "힌디어", "hā-hā-hā", "hi"),
    ("hahaha · xD", "독일어", "xD = 눈 감고 웃는 얼굴", "de"),
]


def laugh_cloud():
    pos = [(30, 40), (250, 18), (480, 52), (90, 140), (380, 128), (30, 250), (230, 232), (470, 214), (130, 340), (400, 330)]
    parts = []
    for i, ((t, lang, note, code), (x, y)) in enumerate(zip(LAUGHS, pos)):
        w = max(120, len(t) * 17 + 34)
        parts.append(f'<g class="lb lb{i % 4}" transform="translate({x},{y})"><rect width="{w}" height="58" rx="22"/>'
                     f'<path d="M24 56 l-6 16 l20 -16z" class="lbt"/>'
                     f'<text x="{w / 2}" y="30" text-anchor="middle" class="lbx" lang="{code}">{esc(t)}</text>'
                     f'<text x="{w / 2}" y="48" text-anchor="middle" class="lbl">{esc(lang)}</text></g>')
    return f'<svg class="laughs" viewBox="0 0 680 420" role="img" aria-label="열 개 언어의 웃음소리 표기">{"".join(parts)}</svg>'


def laugh_table():
    return "".join(f'<li><b lang="{c}">{esc(t)}</b><span>{esc(l)}</span><small>{esc(n)}</small></li>' for t, l, n, c in LAUGHS)


# 권별 표지 무늬 (흰 선 그림)
_S = 'fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
MOTIFS = [
    f'<path {_S} d="M20 30 h70 a10 10 0 0 1 10 10 v28 a10 10 0 0 1 -10 10 h-44 l-18 14 v-14 h-8 a10 10 0 0 1 -10 -10 v-28 a10 10 0 0 1 10 -10z"/><text x="58" y="62" text-anchor="middle" font-size="22" fill="currentColor" font-weight="700">하하</text>',
    f'<circle {_S} cx="60" cy="66" r="18"/><circle {_S} cx="34" cy="38" r="8"/><circle {_S} cx="52" cy="28" r="8"/><circle {_S} cx="72" cy="28" r="8"/><circle {_S} cx="88" cy="40" r="8"/>',
    f'<path {_S} d="M30 70 c-14 -4 -14 -26 0 -30 c0 -16 22 -22 30 -10 c8 -12 30 -6 30 10 c14 4 14 26 0 30 c-4 12 -22 14 -30 4 c-8 10 -26 8 -30 -4z"/><path {_S} d="M60 34 v40 M44 50 q8 6 16 0 M60 58 q8 6 16 0"/>',
    f'<path {_S} d="M34 22 h52 M34 98 h52 M40 22 c0 24 40 30 40 38 c0 8 -40 14 -40 38 M80 22 c0 24 -40 30 -40 38 c0 8 40 14 40 38"/>',
    f'<circle {_S} cx="60" cy="60" r="36"/><path {_S} d="M24 60 h72 M60 24 c-16 20 -16 52 0 72 M60 24 c16 20 16 52 0 72 M30 40 h60 M30 80 h60"/>',
    f'<path {_S} d="M24 70 h72 M36 70 c0 -26 4 -36 24 -36 s24 10 24 36"/><path {_S} d="M30 84 q30 14 60 0"/>',
    f'<path {_S} d="M22 30 h76 v60 h-76z M22 50 h76 M22 70 h76 M47 30 v60 M73 30 v60"/><circle cx="60" cy="60" r="6" fill="currentColor"/>',
    f'<path {_S} d="M26 84 l6 -44 l18 20 l10 -28 l10 28 l18 -20 l6 44z M26 94 h68"/>',
    f'<path {_S} d="M44 40 c0 -14 32 -14 32 2 c0 12 -16 12 -16 26 M60 84 v2"/><path {_S} d="M20 100 h80" stroke-dasharray="4 8"/>',
    f'<path {_S} d="M18 60 h84 M20 60 c10 -40 20 -40 30 0 s20 40 30 0 s14 -30 20 -10"/><path {_S} d="M18 96 v-76"/>',
    f'<path {_S} d="M14 46 l46 -20 l46 20 l-46 20z M34 56 v20 c0 10 52 10 52 0 v-20 M100 48 v26"/>',
    f'<path {_S} d="M60 18 l10 26 l28 2 l-22 18 l8 28 l-24 -16 l-24 16 l8 -28 l-22 -18 l28 -2z"/><circle {_S} cx="96" cy="94" r="4"/><circle {_S} cx="22" cy="92" r="3"/>',
]


def vol_motif(i):
    return f'<svg class="motif" viewBox="0 0 120 120" aria-hidden="true">{MOTIFS[i % len(MOTIFS)]}</svg>'


# 탐험 아이콘
ICONS = {
    "cases": '<circle cx="26" cy="26" r="14"/><path d="M36 36 l12 12"/><path d="M20 26 h12 M26 20 v12"/>',
    "curiosity": '<path d="M18 18 c0 -12 26 -12 26 2 c0 10 -13 10 -13 22 M31 52 v1"/>',
    "theories": '<path d="M32 10 v42 M14 52 h36 M12 22 h40 M12 22 l-6 16 h12z M52 22 l-6 16 h12z"/>',
    "people": '<circle cx="22" cy="20" r="8"/><circle cx="44" cy="22" r="6"/><path d="M8 52 c0 -14 28 -14 28 0 M36 50 c0 -10 20 -10 20 0"/>',
    "concepts": '<path d="M10 14 h18 c4 0 4 4 4 4 v34 c0 -4 -4 -4 -4 -4 h-18z M54 14 h-18 c-4 0 -4 4 -4 4 v34 c0 -4 4 -4 4 -4 h18z"/>',
    "hypotheses": '<path d="M24 8 v18 l-14 24 c-2 4 0 6 4 6 h36 c4 0 6 -2 4 -6 l-14 -24 v-18 M20 8 h24 M16 42 h32"/>',
    "divisions": '<path d="M8 14 l16 -6 l16 6 l16 -6 v42 l-16 6 l-16 -6 l-16 6z M24 8 v42 M40 14 v42"/>',
    "library": '<path d="M10 52 h44 M14 52 v-36 h8 v36 M26 52 v-40 h8 v40 M38 52 l6 -34 l8 2 l-6 34"/>',
    "reports": '<path d="M16 8 h22 l12 12 v36 h-34z M38 8 v12 h12 M22 30 h20 M22 38 h20 M22 46 h12"/>',
    "academy": '<path d="M6 24 l26 -12 l26 12 l-26 12z M16 30 v12 c0 6 32 6 32 0 v-12"/>',
    "languages": '<circle cx="32" cy="32" r="22"/><path d="M10 32 h44 M32 10 c-10 12 -10 32 0 44 M32 10 c10 12 10 32 0 44"/>',
}


def icon(key):
    return f'<svg class="ico" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">{ICONS.get(key, "")}</g></svg>'


def tension_curve():
    """사례 페이지용: 웃음의 일반적 긴장 곡선."""
    return '''<svg class="tension" viewBox="0 0 640 150" role="img" aria-label="긴장 곡선: 셋업에서 긴장이 오르고 펀치에서 풀린다">
<line x1="30" y1="125" x2="620" y2="125" class="tn-ax"/><line x1="30" y1="125" x2="30" y2="15" class="tn-ax"/>
<path d="M30 118 C 150 115, 260 90, 380 55 S 450 25, 470 22 L 482 112 C 520 116, 580 118, 620 118" class="tn-c"/>
<circle cx="470" cy="22" r="6" class="tn-d"/>
<text x="60" y="108" class="tn-t">① 셋업: 기대가 쌓인다</text><text x="300" y="56" class="tn-t">② 전환 장치</text>
<text x="490" y="40" class="tn-t">③ 펀치: 긴장이 한 번에</text><text x="500" y="105" class="tn-t">풀리며 웃음</text>
<text x="34" y="12" class="tn-s">긴장·기대</text><text x="590" y="142" class="tn-s">시간</text></svg>'''
