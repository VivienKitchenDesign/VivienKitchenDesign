/* Vivien Kitchen Design: site behaviour. Every block checks that its elements exist,
   so the same file works on the home page, the article pages and the single-file version. */
(function () {
  var d = document, h = d.documentElement;
  var WA = 'https://wa.me/60187711702';

  /* ---------- Home page: lay out the rest of the page once the first screen is up, or at the first touch ---------- */
  var full = function () { d.documentElement.classList.remove('fast'); };
  if (d.documentElement.classList.contains('fast')) {
    window.addEventListener('load', function () { setTimeout(full, 300); });
    ['pointerdown', 'click', 'keydown', 'wheel', 'touchstart'].forEach(function (n) { d.addEventListener(n, full, { capture: true, once: true, passive: true }); });
  }

  /* ---------- Section background photos load just before they scroll into view ---------- */
  var bgs = d.querySelectorAll('[data-bg]');
  function showBg(e) { e.style.backgroundImage = 'url(' + e.getAttribute('data-bg') + ')'; e.removeAttribute('data-bg'); }
  if ('IntersectionObserver' in window) {
    var bio = new IntersectionObserver(function (es) {
      es.forEach(function (x) { if (x.isIntersecting) { showBg(x.target); bio.unobserve(x.target); } });
    }, { rootMargin: '800px 0px' });
    bgs.forEach(function (e) { bio.observe(e); });
  } else { bgs.forEach(showBg); }

  /* ---------- Language switcher (中文 / English / Malay) ---------- */
  var T = window.T || {}, IX = { en: 0, ms: 1 }, LG = { zh: 'zh-CN', en: 'en', ms: 'ms' };
  var PRE = { zh: '观看视频：', en: 'Watch video: ', ms: 'Tonton video: ' };
  var TT = d.title, nodes = [], attrs = [];
  var w = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT), n;
  while ((n = w.nextNode())) {
    if (/^(SCRIPT|STYLE)$/.test(n.parentNode.nodeName)) continue;
    var k = n.nodeValue.trim();
    if (T[k]) nodes.push([n, n.nodeValue, k]);
  }
  d.querySelectorAll('[alt],[aria-label]').forEach(function (e) {
    ['alt', 'aria-label'].forEach(function (a) {
      var v = e.getAttribute(a), p = false;
      if (!v) return;
      if (v.indexOf(PRE.zh) === 0) { p = true; v = v.slice(PRE.zh.length); }
      if (T[v]) attrs.push([e, a, v, p]);
    });
  });
  function setLang(l) {
    if (!LG[l]) l = 'zh';
    nodes.forEach(function (x) { x[0].nodeValue = l === 'zh' ? x[1] : x[1].replace(x[2], T[x[2]][IX[l]]); });
    attrs.forEach(function (x) { x[0].setAttribute(x[1], (x[3] ? PRE[l] : '') + (l === 'zh' ? x[2] : T[x[2]][IX[l]])); });
    h.lang = LG[l];
    d.title = l === 'zh' || !T[TT] ? TT : T[TT][IX[l]];
    d.querySelectorAll('.lang button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.l === l); });
    try { localStorage.setItem('vl', l); } catch (e) {}
  }
  // Single-file version: buttons switch language in place. The multi-page site has real links
  // (/, /en/, /ms/) and no dictionary, so this part does nothing there.
  if (window.T) {
    d.querySelectorAll('.lang button').forEach(function (b) { b.onclick = function () { setLang(b.dataset.l); }; });
    var saved = 'en';   // English first, like the website
    try { saved = localStorage.getItem('vl') || 'en'; } catch (e) {}
    if (saved !== 'zh') setLang(saved);
  }
  function lang() { return (h.lang || 'zh').slice(0, 2); }

  /* ---------- Portfolio filter + lightbox ---------- */
  var lb = d.getElementById('lb'), lbc = d.getElementById('lbc');
  var mi = [].slice.call(d.querySelectorAll('.mi')), ti = [].slice.call(d.querySelectorAll('button.ti'));
  d.querySelectorAll('.tab').forEach(function (b) {
    b.onclick = function () {
      d.querySelectorAll('.tab').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      mi.forEach(function (i) { i.hidden = b.dataset.f !== 'all' && i.dataset.c !== b.dataset.f; });
    };
  });
  if (lb && lbc) {
    var cur = [], ix = 0;
    var show = function () {
      var i = cur[ix], img = i.querySelector('img').cloneNode(true);
      ['loading', 'style', 'srcset', 'sizes'].forEach(function (a) { img.removeAttribute(a); });   // enlarged: the full-size original
      lbc.replaceChildren(img);
      var b = i.querySelector('.ov b,.cap b'), g = i.querySelector('.ov i');
      d.getElementById('lbn').textContent = b ? b.textContent : '';
      d.getElementById('lbt').textContent = (g ? g.textContent + '  ·  ' : '') + (ix + 1) + ' / ' + cur.length;
    };
    var open = function (list, i) { cur = list; ix = list.indexOf(i); show(); lb.hidden = false; lb.querySelector('.lbx').focus(); };
    var go = function (s) { ix = (ix + s + cur.length) % cur.length; show(); };
    var close = function () { lb.hidden = true; };
    mi.forEach(function (i) { i.onclick = function () { open(mi.filter(function (x) { return !x.hidden; }), i); }; });
    ti.forEach(function (i) { i.onclick = function () { open(ti, i); }; });
    lb.querySelector('.lbx').onclick = close;
    lb.querySelector('.lp').onclick = function () { go(-1); };
    lb.querySelector('.ln').onclick = function () { go(1); };
    lb.onclick = function (e) { if (e.target === lb) close(); };
    d.addEventListener('keydown', function (e) {
      if (lb.hidden) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowLeft') go(-1);
      if (e.key === 'ArrowRight') go(1);
    });
  }

  /* ---------- Appointment form: no backend, so "Send" opens a prefilled WhatsApp message ---------- */
  var f = d.getElementById('apf'), st = d.getElementById('aps');
  if (f) {
    var M = {
      zh: ['请先填写姓名。', '正在打开 WhatsApp，请在对话中发送预约信息。'],
      en: ['Please enter your name.', 'Opening WhatsApp, please send the message to confirm your appointment.'],
      ms: ['Sila masukkan nama anda.', 'Membuka WhatsApp, sila hantar mesej untuk mengesahkan temu janji anda.']
    };
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var m = M[lang()] || M.zh, nm = f.elements.name;
      if (!nm.value.trim()) { nm.classList.add('err'); st.textContent = m[0]; nm.focus(); return; }
      nm.classList.remove('err');
      var v = function (k) { return f.elements[k].value.trim() || '-'; };
      var msg = 'Hi, I would like to make an appointment.\nName: ' + v('name') + '\nPhone: ' + v('phone') +
        '\nArea: ' + v('area') + '\nMessage: ' + v('message');
      window.open(WA + '?text=' + encodeURIComponent(msg), '_blank', 'noopener');
      st.textContent = m[1];
    });
  }

  /* ---------- Floating button hides while the booking area is on screen ---------- */
  var fab = d.getElementById('fab');
  if (fab && 'IntersectionObserver' in window) {
    var fio = new IntersectionObserver(function (es) {
      es.forEach(function (x) { x.target._vis = x.isIntersecting; });
      fab.classList.toggle('off', ['appointment', 'cta', 'contact'].some(function (id) { var el = d.getElementById(id); return el && el._vis; }));
    }, { threshold: 0.15 });
    ['appointment', 'cta', 'contact'].forEach(function (id) { var el = d.getElementById(id); if (el) fio.observe(el); });
  }

  /* ---------- Hash routes for the single-file version (#honeycomb, #jb ...) ---------- */
  var main = d.getElementById('top'), arts = [].slice.call(d.querySelectorAll('#articles .art'));
  if (arts.length && main) {
    var ids = arts.map(function (a) { return a.id; });
    var route = function () {
      var id = '';
      try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
      var isA = ids.indexOf(id) > -1;
      main.hidden = isA;
      arts.forEach(function (a) { a.hidden = a.id !== id; });
      if (isA) window.scrollTo(0, 0);
      else if (id) { var el = d.getElementById(id); if (el) requestAnimationFrame(function () { el.scrollIntoView(); }); }
    };
    addEventListener('hashchange', route);
    route();
  }

  /* ---------- Reviews arrows ---------- */
  var rvt = d.querySelector('.rvt');
  if (rvt) d.querySelectorAll('.rvn').forEach(function (b) {
    b.onclick = function () { rvt.scrollBy({ left: (+b.dataset.d) * (rvt.firstElementChild.offsetWidth + 20), behavior: 'smooth' }); };
  });

  /* ---------- Light motion: progress bar, header shadow, scroll reveal ---------- */
  h.classList.add('js');
  var pg = d.createElement('div'); pg.id = 'prog'; d.body.appendChild(pg);
  var hd = d.querySelector('header');
  var sc = function () {
    var y = window.scrollY, m = h.scrollHeight - innerHeight;
    pg.style.transform = 'scaleX(' + (m > 0 ? y / m : 0) + ')';
    if (hd) hd.classList.toggle('sc', y > 10);
  };
  addEventListener('scroll', sc, { passive: true }); sc();
  var sel = '.sh,.about .ph,.about h2,.about p,.pts>div,.card,.brands .bt,.blogos,.mas>.mi,.vc,.tg>.ti,.fq .fqi,details.fa,.aptc,.ctac,.side,.fc';
  var els = [].slice.call(d.querySelectorAll(sel.split(',').map(function (x) { return 'main ' + x; }).join(',')));
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  els.forEach(function (e) {
    e.classList.add('rv');
    var i = [].indexOf.call(e.parentNode.children, e);
    e.style.setProperty('--d', Math.min(i % 6, 5) * 0.08 + 's');
  });
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (x) { if (x.isIntersecting) { x.target.classList.add('in'); io.unobserve(x.target); } });
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  els.forEach(function (e) { io.observe(e); });
  setTimeout(function () {
    els.forEach(function (e) { var r = e.getBoundingClientRect(); if (r.top < innerHeight && r.bottom > 0) e.classList.add('in'); });
  }, 1500);
})();
