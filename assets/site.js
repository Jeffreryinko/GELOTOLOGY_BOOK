/* 웃음학 — 사이트 공통 스크립트: 테마, 글자 크기, 나의 서재(책갈피·읽음·메모·이어 읽기), 홈, 검색 */
(function () {
  var BASE = (document.currentScript && document.currentScript.src || '').replace(/assets\/site\.js.*$/, '');
  var R = document.documentElement;
  function get(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d } catch (e) { return d } }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)) } catch (e) { } }
  function $(id) { return document.getElementById(id) }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] }) }

  /* 테마: 자동 → 밝게 → 세피아 → 다크 */
  var THEMES = ['', 'light', 'sepia', 'dark'], TNAME = { '': '자동', light: '밝게', sepia: '세피아', dark: '다크' };
  var th = $('thBtn');
  if (th) {
    var cur = ''; try { cur = localStorage.getItem('gl-theme') || '' } catch (e) { }
    th.title = '테마: ' + TNAME[cur];
    th.onclick = function () {
      var i = (THEMES.indexOf(cur) + 1) % THEMES.length; THEMES.forEach(function (t) { if (t) R.classList.remove(t) });
      cur = THEMES[i]; if (cur) R.classList.add(cur);
      try { cur ? localStorage.setItem('gl-theme', cur) : localStorage.removeItem('gl-theme') } catch (e) { }
      th.title = '테마: ' + TNAME[cur]; toast('테마: ' + TNAME[cur]);
    };
  }
  /* 글자 크기 */
  function fsz(d) {
    var v = parseFloat(getComputedStyle(R).getPropertyValue('--fs')) || 1; v = Math.min(1.5, Math.max(0.8, Math.round((v + d) * 100) / 100));
    R.style.setProperty('--fs', v); try { localStorage.setItem('gl-fs', v) } catch (e) { } toast('글자 ' + Math.round(v * 100) + '%');
  }
  if ($('fsUp')) { $('fsUp').onclick = function () { fsz(0.08) }; $('fsDn').onclick = function () { fsz(-0.08) } }
  var tt; function toast(m) { var t = $('glToast'); if (!t) { t = document.createElement('div'); t.id = 'glToast'; t.className = 'toast'; document.body.appendChild(t) } t.textContent = m; t.classList.add('on'); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('on') }, 1300) }

  /* 장 페이지 */
  var head = document.querySelector('[data-ch]');
  if (head) {
    var id = head.dataset.ch, title = head.dataset.title;
    put('gl-last', { id: id, t: title, ts: Date.now() });
    var bm = get('gl-bm', []), rd = get('gl-read', []);
    function paint() {
      $('bmBtn').textContent = bm.indexOf(id) > -1 ? '★ 책갈피됨' : '☆ 책갈피'; $('bmBtn').classList.toggle('on', bm.indexOf(id) > -1);
      $('rdBtn').textContent = rd.indexOf(id) > -1 ? '✓ 읽음' : '○ 읽음 표시'; $('rdBtn').classList.toggle('on', rd.indexOf(id) > -1);
    }
    $('bmBtn').onclick = function () { var i = bm.indexOf(id); i > -1 ? bm.splice(i, 1) : bm.push(id); put('gl-bm', bm); paint() };
    $('rdBtn').onclick = function () { var i = rd.indexOf(id); i > -1 ? rd.splice(i, 1) : rd.push(id); put('gl-read', rd); paint() };
    paint();
    var pg = document.querySelector('.pager');
    if (pg && 'IntersectionObserver' in window) {
      var t0 = Date.now(), io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting && Date.now() - t0 > 20000 && rd.indexOf(id) < 0) { rd.push(id); put('gl-read', rd); paint(); toast('읽음으로 표시했어요'); io.disconnect() } })
      }); io.observe(pg);
    }
    var memo = $('memo'), notes = get('gl-notes', {}), mt;
    if (memo) {
      memo.value = (notes[id] && notes[id].x) || '';
      memo.oninput = function () { clearTimeout(mt); mt = setTimeout(function () { notes = get('gl-notes', {}); if (memo.value.trim()) notes[id] = { x: memo.value, t: title, ts: Date.now() }; else delete notes[id]; put('gl-notes', notes); $('memoSt').textContent = '저장됨' }, 500) };
    }
  }

  /* 홈 */
  var rs = $('resume');
  if (rs) {
    var last = get('gl-last', null);
    if (last) { rs.hidden = false; rs.innerHTML = '<span>이어서 읽기</span><a href="' + BASE + 'ch/' + esc(last.id) + '.html"><b>' + esc(last.id) + '</b> ' + esc(last.t) + ' →</a>' }
    var rd2 = get('gl-read', []);
    document.querySelectorAll('.cover[data-vol]').forEach(function (c) {
      var n = rd2.filter(function (x) { return x.indexOf(c.dataset.vol) === 0 }).length, tot = +c.dataset.n;
      c.querySelector('.prog i').style.width = (n / tot * 100) + '%'; if (n) c.querySelector('.pr').textContent = '· ' + n + '장 읽음';
    });
    var T = window.GL_TODAY;
    if (T) {
      var d = new Date(), k = d.getFullYear() * 400 + d.getMonth() * 32 + d.getDate();
      var c = T.c[k % T.c.length], q = T.q[(k * 7) % T.q.length];
      var a = $('tCase'); a.querySelector('h3').textContent = c.t; a.querySelector('p').textContent = c.s; a.querySelector('a').href = BASE + 'cases/' + c.id + '.html';
      var b = $('tQ'); b.querySelector('h3').textContent = q.l; b.querySelector('p').textContent = q.id + ' · ' + q.t; b.querySelector('a').href = BASE + 'ch/' + q.id + '.html';
    }
  }

  /* 검색 */
  var sq = $('sq');
  if (sq) {
    var IDX = null, kind = '', box = $('sr'), kk = $('sk');
    fetch(BASE + 'assets/search.json').then(function (r) { return r.json() }).then(function (j) {
      IDX = j; var kinds = {}; j.forEach(function (x) { kinds[x[0]] = (kinds[x[0]] || 0) + 1 });
      kk.innerHTML = '<button class="chip on" data-v="">전체</button>' + Object.keys(kinds).map(function (k) { return '<button class="chip" data-v="' + k + '">' + k + ' <small>' + kinds[k] + '</small></button>' }).join('');
      kk.onclick = function (e) { var b = e.target.closest('.chip'); if (!b) return; [].forEach.call(kk.children, function (x) { x.classList.remove('on') }); b.classList.add('on'); kind = b.dataset.v; run() };
      var u = new URLSearchParams(location.search).get('q'); if (u) sq.value = u; run();
    });
    function run() {
      if (!IDX) return; var t = sq.value.trim().toLowerCase(); if (!t) { box.innerHTML = '<p class="sub">검색어를 입력하세요.</p>'; return }
      var ws = t.split(/\s+/), out = [];
      IDX.forEach(function (x) {
        if (kind && x[0] !== kind) return; var hay = (x[1] + ' ' + x[2] + ' ' + x[4]).toLowerCase(), ok = ws.every(function (w) { return hay.indexOf(w) > -1 });
        if (ok) out.push([(x[1].toLowerCase().indexOf(ws[0]) > -1 ? 0 : 1), x]);
      });
      out.sort(function (a, b) { return a[0] - b[0] });
      box.innerHTML = '<p class="sub">' + out.length + '건</p>' + out.slice(0, 200).map(function (o) {
        var x = o[1]; return '<a class="sitem" href="' + BASE + x[3] + '"><span class="sk">' + esc(x[0]) + '</span><b>' + esc(x[1]) + '</b><small>' + esc(x[2]).slice(0, 140) + '</small></a>'
      }).join('');
    }
    var st; sq.oninput = function () { clearTimeout(st); st = setTimeout(run, 120) };
  }

  /* 나의 서재 */
  var me = $('me');
  if (me) {
    fetch(BASE + 'assets/chapters.json').then(function (r) { return r.json() }).then(function (CH) {
      var by = {}; CH.forEach(function (c) { by[c.id] = c });
      function render() {
        var bm = get('gl-bm', []), rd = get('gl-read', []), nt = get('gl-notes', {}), last = get('gl-last', null), h = '';
        if (last) h += '<div class="resume"><span>마지막으로 연 장</span><a href="ch/' + esc(last.id) + '.html"><b>' + esc(last.id) + '</b> ' + esc(last.t) + ' →</a></div>';
        h += '<h3 class="sec">진도 <small>' + rd.length + ' / ' + CH.length + '장</small></h3><div class="vprog">';
        var vols = {}; CH.forEach(function (c) { (vols[c.v] = vols[c.v] || { n: c.vn, all: [], } ).all.push(c.id) });
        Object.keys(vols).forEach(function (v) { var o = vols[v], n = o.all.filter(function (x) { return rd.indexOf(x) > -1 }).length; h += '<a href="volumes/' + v + '.html"><span>' + (+v.slice(1)) + '권 ' + esc(o.n) + '</span><i style="--w:' + (n / o.all.length * 100) + '%"></i><small>' + n + '/' + o.all.length + '</small></a>' });
        h += '</div><h3 class="sec">책갈피 <small>' + bm.length + '</small></h3>';
        h += bm.length ? '<ul class="replist">' + bm.map(function (i) { return by[i] ? '<li><a href="ch/' + i + '.html">' + i + ' · ' + esc(by[i].t) + '</a></li>' : '' }).join('') + '</ul>' : '<p class="sub">장 페이지 위쪽의 ☆ 책갈피를 누르면 여기에 모입니다.</p>';
        var ks = Object.keys(nt).sort(function (a, b) { return nt[b].ts - nt[a].ts });
        h += '<h3 class="sec">메모 <small>' + ks.length + '</small></h3>';
        h += ks.length ? ks.map(function (i) { return '<div class="note-item"><a href="ch/' + i + '.html">' + i + ' · ' + esc(nt[i].t) + '</a><p>' + esc(nt[i].x).replace(/\n/g, '<br>') + '</p></div>' }).join('') : '<p class="sub">장 페이지 맨 아래 \'나의 메모\'에 쓴 글이 모입니다.</p>';
        me.innerHTML = h;
      }
      render();
      $('exp').onclick = function () { $('io').value = JSON.stringify({ bm: get('gl-bm', []), read: get('gl-read', []), notes: get('gl-notes', {}) }); $('io').select() };
      $('imp').onclick = function () { try { var o = JSON.parse($('io').value); var uni = function (a, b) { return a.concat(b.filter(function (x) { return a.indexOf(x) < 0 })) }; put('gl-bm', uni(get('gl-bm', []), o.bm || [])); put('gl-read', uni(get('gl-read', []), o.read || [])); var n = get('gl-notes', {}); for (var k in (o.notes || {})) n[k] = o.notes[k]; put('gl-notes', n); render(); toast('가져왔어요') } catch (e) { toast('글 형식이 맞지 않아요') } };
      $('clr').onclick = function () { if (confirm('책갈피·읽음·메모를 모두 지울까요?')) { ['gl-bm', 'gl-read', 'gl-notes', 'gl-last'].forEach(function (k) { localStorage.removeItem(k) }); render() } };
    });
  }

  /* 해시로 온 항목 강조 */
  if (location.hash.length > 1) { var e = document.getElementById(decodeURIComponent(location.hash.slice(1))); if (e && e.classList) e.classList.add('hl') }
})();
