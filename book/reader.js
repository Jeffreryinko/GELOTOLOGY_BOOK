/* 웃음학 책 모드 리더 — 오닉스 7인치 / 갤럭시 폴드6 펼침·접힘 */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var flow = $('flow'), clip = $('clip'), bar = $('bar');
  var KEY = 'gl-book-v1';
  var S = { vol: 'V01', mode: 'orig', fs: 19, device: 'auto', theme: 'paper', chap: null, frac: 0, autoFs: false };
  try { Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
  var index = [], volData = null, L = { step: 1, pages: 1, starts: [], ids: [] }, page = 0;

  function save() {
    var c = currentChap();
    if (c) { S.chap = c.id; S.frac = c.len > 1 ? (page - c.start) / (c.len) : 0; }
    try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {}
  }

  function isEink() { return S.device === 'onyx7'; }
  function spread() {
    if (S.device === 'foldOpen') return true;
    if (S.device === 'onyx7' || S.device === 'foldClosed') return false;
    var w = window.innerWidth, h = window.innerHeight;
    return w >= 640 && w / h >= 0.8;
  }
  function narrow() {
    if (S.device === 'foldClosed') return true;
    if (S.device === 'auto') return window.innerWidth < 430;
    return false;
  }

  function applyClasses() {
    var b = document.body;
    b.className = '';
    if (isEink()) b.classList.add('eink'); else if (S.theme !== 'paper') b.classList.add('t-' + S.theme);
    if (narrow()) b.classList.add('narrow');
    var fs = S.fs;
    if (narrow() && S.device === 'foldClosed') fs = Math.max(15, fs - 2);
    if (isEink()) fs = fs + 1;
    document.documentElement.style.setProperty('--fs', fs + 'px');
    document.querySelectorAll('.seg button[data-mode]').forEach(function (x) { x.classList.toggle('on', x.dataset.mode === S.mode); });
    $('device').value = S.device; $('theme').value = S.theme; $('theme').disabled = isEink();
  }

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function render() {
    var v = volData, n = parseInt(v.id.slice(1), 10);
    var h = '<section class="vol-title"><div class="k">제' + n + '권</div><h1>' + esc(v.name) + '</h1><p>' + esc(v.blurb) + '</p></section>';
    v.chapters.forEach(function (c, i) {
      h += '<section class="chap" data-id="' + c.id + '"><div class="chap-hd"><div class="k">' + n + '권 ' + (i + 1) + '장 · ' + c.id + '</div><h1>' +
        esc(c.title) + '</h1>' + (c.lede ? '<p class="lede">' + esc(c.lede) + '</p>' : '') + '</div>' + (S.mode === 'read' ? c.read : c.orig) + '</section>';
    });
    flow.innerHTML = h;
  }

  function layout() {
    applyClasses();
    var cs = getComputedStyle(document.documentElement);
    var gap = parseFloat(cs.getPropertyValue('--gap')) || 48;
    if (narrow()) gap = 36;
    var W = clip.clientWidth, H = clip.clientHeight, sp = spread();
    var colW = sp ? (W - gap) / 2 : W;
    flow.style.width = W + 'px';
    flow.style.columnWidth = colW + 'px';
    flow.style.columnGap = gap + 'px';
    flow.style.columnCount = sp ? 2 : 1;
    flow.style.height = H + 'px';
    var unit = colW + gap;
    var cols = Math.max(1, Math.round((flow.scrollWidth + gap) / unit));
    L.step = W + gap;
    L.pages = sp ? Math.ceil(cols / 2) : cols;
    L.starts = []; L.ids = [];
    var secs = flow.querySelectorAll('.chap');
    secs.forEach(function (el) {
      var col = Math.round(el.offsetLeft / unit);
      L.starts.push(sp ? Math.floor(col / 2) : col);
      L.ids.push(el.dataset.id);
    });
  }

  function currentChap() {
    if (!L.ids.length) return null;
    var i = 0;
    for (var k = 0; k < L.starts.length; k++) if (L.starts[k] <= page) i = k;
    var start = L.starts[i], end = (i + 1 < L.starts.length ? L.starts[i + 1] : L.pages);
    if (page < L.starts[0]) return { id: null, i: -1, start: 0, len: L.starts[0] };
    return { id: L.ids[i], i: i, start: start, len: Math.max(1, end - start) };
  }

  function go(p) {
    page = Math.max(0, Math.min(L.pages - 1, p));
    flow.style.transform = 'translateX(' + (-page * L.step) + 'px)';
    var c = currentChap();
    if (c && c.id) {
      var ch = volData.chapters[c.i];
      $('chapName').textContent = ch.title;
      $('pageNo').textContent = (page - c.start + 1) + ' / ' + c.len + ' 쪽 · 권 ' + (page + 1) + '/' + L.pages;
    } else {
      $('chapName').textContent = volData.name;
      $('pageNo').textContent = (page + 1) + ' / ' + L.pages;
    }
    save();
  }

  function goChap(id, frac) {
    var i = L.ids.indexOf(id);
    if (i < 0) { go(0); return; }
    var start = L.starts[i], end = i + 1 < L.starts.length ? L.starts[i + 1] : L.pages;
    go(start + Math.round((frac || 0) * (end - start)));
  }

  function relayoutKeep() {
    var c = currentChap(), id = c && c.id, frac = c && c.id ? (page - c.start) / c.len : 0;
    layout();
    if (id) goChap(id, frac); else go(0);
  }

  function loadVol(vid, chapId, frac) {
    return fetch('data/' + vid + '.json').then(function (r) { return r.json(); }).then(function (d) {
      volData = d; S.vol = vid; $('vol').value = vid;
      render();
      var fontsReady = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
      return fontsReady.then(function () {
        layout();
        if (chapId) goChap(chapId, frac); else go(0);
        buildToc();
      });
    });
  }

  function buildToc() {
    var v = volData, cur = currentChap();
    $('tocTitle').textContent = '제' + parseInt(v.id.slice(1), 10) + '권 ' + v.name;
    $('tocList').innerHTML = v.chapters.map(function (c, i) {
      return '<li><a href="#' + c.id + '" data-id="' + c.id + '" class="' + (cur && cur.id === c.id ? 'cur' : '') + '"><small>' + (i + 1) + '장</small>' + esc(c.title) + '</a></li>';
    }).join('');
  }

  // ---------- 전체화면 ----------
  var root = document.documentElement;
  function isFs() { return !!(document.fullscreenElement || document.webkitFullscreenElement); }
  function enterFs() {
    var r = root.requestFullscreen || root.webkitRequestFullscreen;
    if (r && !isFs()) { try { var p = r.call(root, { navigationUI: 'hide' }); if (p && p.catch) p.catch(function () {}); } catch (e) {} }
  }
  function exitFs() {
    var x = document.exitFullscreen || document.webkitExitFullscreen;
    if (x && isFs()) { try { var p = x.call(document); if (p && p.catch) p.catch(function () {}); } catch (e) {} }
  }
  function toggleFs() { isFs() ? exitFs() : enterFs(); }
  function syncFsBtn() { $('fsBtn').textContent = isFs() ? '⛶ 전체화면 끄기' : '⛶ 전체화면'; }
  if (!(root.requestFullscreen || root.webkitRequestFullscreen)) $('fsBtn').hidden = true;
  $('fsBtn').addEventListener('click', function () { toggleFs(); });
  document.addEventListener('fullscreenchange', function () { syncFsBtn(); if (isFs()) bar.classList.add('hide'); });
  document.addEventListener('webkitfullscreenchange', syncFsBtn);
  $('autoFs').checked = !!S.autoFs;
  $('autoFs').addEventListener('change', function () { S.autoFs = this.checked; save(); if (S.autoFs) enterFs(); });
  // 브라우저는 사용자의 터치가 있어야 전체화면을 허락하므로, '항상 전체화면'이면 첫 터치 때 들어간다
  function maybeAutoFs() { if (S.autoFs && !isFs()) enterFs(); }

  // ---------- 입력 ----------
  function next() { go(page + 1); }
  function prev() { go(page - 1); }
  function toggleBar() { bar.classList.toggle('hide'); }
  $('tapL').addEventListener('click', function () { maybeAutoFs(); prev(); });
  $('tapR').addEventListener('click', function () { maybeAutoFs(); next(); });
  $('tapM').addEventListener('click', toggleBar);
  document.addEventListener('keydown', function (e) {
    var k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || k === ' ' || k === 'ArrowDown') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'ArrowUp') { e.preventDefault(); prev(); }
    else if (k === 'f' || k === 'F') { toggleFs(); }
  });
  var tx = null, ty = null;
  $('stage').addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; ty = e.touches[0].clientY; }, { passive: true });
  $('stage').addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) { e.preventDefault(); dx < 0 ? next() : prev(); }
    tx = null;
  });

  $('vol').addEventListener('change', function () { loadVol(this.value); });
  $('tocBtn').addEventListener('click', function () { buildToc(); $('toc').hidden = false; });
  $('tocClose').addEventListener('click', function () { $('toc').hidden = true; });
  $('tocList').addEventListener('click', function (e) {
    var a = e.target.closest('a'); if (!a) return;
    e.preventDefault(); $('toc').hidden = true; goChap(a.dataset.id, 0);
  });
  document.querySelectorAll('.seg button[data-mode]').forEach(function (b) {
    b.addEventListener('click', function () {
      var c = currentChap(); S.mode = b.dataset.mode; render(); layout();
      if (c && c.id) goChap(c.id, 0); else go(0);
    });
  });
  $('fsUp').addEventListener('click', function () { S.fs = Math.min(30, S.fs + 1); relayoutKeep(); });
  $('fsDown').addEventListener('click', function () { S.fs = Math.max(13, S.fs - 1); relayoutKeep(); });
  $('device').addEventListener('change', function () { S.device = this.value; relayoutKeep(); });
  $('theme').addEventListener('change', function () { S.theme = this.value; applyClasses(); });
  var rt = null;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(relayoutKeep, 250); });
  var lastH = 0, lastW = 0;
  if (window.ResizeObserver) new ResizeObserver(function () {
    if (!volData) return;
    if (clip.clientHeight !== lastH || clip.clientWidth !== lastW) { lastH = clip.clientHeight; lastW = clip.clientWidth; clearTimeout(rt); rt = setTimeout(relayoutKeep, 120); }
  }).observe(clip);
  if (document.fonts) document.fonts.addEventListener && document.fonts.addEventListener('loadingdone', function () { if (volData) { clearTimeout(rt); rt = setTimeout(relayoutKeep, 120); } });

  // ---------- 시작 ----------
  fetch('data/index.json').then(function (r) { return r.json(); }).then(function (idx) {
    index = idx;
    $('vol').innerHTML = idx.map(function (v) { return '<option value="' + v.id + '">' + parseInt(v.id.slice(1), 10) + '권 ' + esc(v.name) + '</option>'; }).join('');
    var h = decodeURIComponent(location.hash.slice(1));
    applyClasses();
    if (/^V\d\d-C\d\d$/.test(h)) return loadVol(h.slice(0, 3), h, 0);
    if (/^V\d\d$/.test(h)) return loadVol(h);
    return loadVol(S.vol || 'V01', S.chap, S.frac);
  }).then(function () {
    if (window.innerWidth > 0) setTimeout(function () { bar.classList.add('hide'); }, 2500);
  });
})();
