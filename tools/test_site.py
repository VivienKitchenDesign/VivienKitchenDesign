"""Browser test (Playwright + Chromium).   py tools/test_site.py [screenshot-dir]

Multi-page site: every page in / (English, main), /zh/ and /ms/; old /en/ addresses redirect to / at 390px and 1280px: console errors,
horizontal scroll, Chinese left visible on EN/MS pages, links and anchors, wa.me / tel links,
language links go to the same page in the other language, form -> WhatsApp, portfolio lightbox.
Single-file version: the JavaScript language buttons in all 3 languages and the #hash article routes.
"""
import functools, http.server, os, posixpath, re, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'vivien-site')
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
PART = os.environ.get('PART', '')   # '390', '1280' or 'links' runs one part, so the three can run side by side; empty = all
fails = []


def fail(msg):
    fails.append(msg)
    print('FAIL', msg)


http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}'
pages = sorted(os.path.relpath(os.path.join(dp, f), SITE).replace(os.sep, '/')
               for dp, _, fs in os.walk(SITE) for f in fs if f.endswith('.html') and f != '404.html'
               and os.path.basename(dp) != 'en')
lang_of = lambda rel: rel.split('/')[0] if '/' in rel else 'en'
singles = ['', '#honeycomb', '#bespoke', '#layout', '#worktop', '#jb', '#sg', '#cus']

VISIBLE_CJK = '''() => {
  const out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const t = n.nodeValue.trim(), el = n.parentElement;
    if (!t || !/[\\u3400-\\u9fff]/.test(t) || t === '中文') continue;
    if (el.closest('script,style')) continue;
    if (!el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue;
    out.push(t.slice(0, 50));
  }
  document.querySelectorAll('img[alt],[aria-label]').forEach(e => {
    const v = e.getAttribute('alt') || e.getAttribute('aria-label');
    if (v && /[\\u3400-\\u9fff]/.test(v) && e.getClientRects().length) out.push('@' + v.slice(0, 40));
  });
  return out;
}'''


def common_checks(pg, tag, lang, errors):
    pg.add_style_tag(content='section{content-visibility:visible!important}')   # check every section, also those not laid out yet
    if pg.evaluate('document.documentElement.lang').split('-')[0] != lang:
        fail(f'{tag}: html lang is {pg.evaluate("document.documentElement.lang")}')
    sw = pg.evaluate('[document.documentElement.scrollWidth, document.documentElement.clientWidth]')
    if sw[0] > sw[1] + 1:
        wide = pg.evaluate('''() => [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1 && e.getClientRects().length).slice(0,5).map(e => e.tagName + '.' + e.className)''')
        fail(f'{tag}: horizontal scroll {sw} {wide}')
    wrapped = pg.evaluate('''() => [...document.querySelectorAll('header nav a, header .lang a, header .lang button, header .navcta')]
        .filter(e => e.getClientRects().length > 1 || (e.getClientRects().length && e.getBoundingClientRect().height > 44)).map(e => e.textContent.trim())''')
    if wrapped:
        fail(f'{tag}: header labels wrap onto two lines: {wrapped}')
    if lang != 'zh':
        left = pg.evaluate(VISIBLE_CJK)
        if left:
            fail(f'{tag}: Chinese visible: {left[:6]}')
    if errors:
        fail(f'{tag}: console errors {errors[:3]}')


with sync_playwright() as p:
    br = p.chromium.launch()
    for width in [w for w in (390, 1280) if PART in ('', str(w))]:
        ctx = br.new_context(viewport={'width': width, 'height': 860}, reduced_motion='reduce')
        pg = ctx.new_page()
        errors = []
        pg.on('console', lambda m: m.type == 'error' and errors.append(m.text))
        pg.on('pageerror', lambda e: errors.append(str(e)))
        for rel in pages:
            errors.clear()
            pg.goto(f'{BASE}/vivien-site/{rel}', wait_until='load')
            pg.wait_for_timeout(100)
            common_checks(pg, f'{rel} @{width}', lang_of(rel), errors)
            if SHOTS and rel in ('zh/index.html', 'ms/honeycomb-aluminium-cabinet.html', 'index.html'):
                pg.screenshot(path=os.path.join(SHOTS, f'{rel.replace("/", "_")}-{width}.png'))
        for h in singles:          # single file: JS language buttons
            for lang in ('zh', 'en', 'ms'):
                errors.clear()
                pg.goto('about:blank')
                pg.goto(f'{BASE}/vivien-kitchen.html{h}', wait_until='load')
                pg.click(f'.lang button[data-l="{lang}"]')
                pg.wait_for_timeout(150)
                common_checks(pg, f'single{h} @{width} {lang}', lang, errors)
        ctx.close()

    if PART in ('390', '1280'):   # this part only covers one width
        print('FAILED' if fails else f'Part {PART} passed.')
        br.close()
        sys.exit(1 if fails else 0)

    # ---- links, anchors, wa.me, tel ----
    ctx = br.new_context(viewport={'width': 1280, 'height': 860})
    pg = ctx.new_page()
    ids = {}
    for rel in pages:
        pg.goto(f'{BASE}/vivien-site/{rel}')
        ids[rel] = set(pg.eval_on_selector_all('[id]', 'es => es.map(e => e.id)'))
    for rel in pages:
        pg.goto(f'{BASE}/vivien-site/{rel}')
        for href in pg.eval_on_selector_all('a[href]', 'es => es.map(e => e.getAttribute("href"))'):
            if href.startswith('http'):
                if 'wa.me' in href and not href.startswith('https://wa.me/60187711702'):
                    fail(f'{rel}: bad WhatsApp link {href}')
                continue
            if href.startswith('tel:'):
                if href != 'tel:+60187711702':
                    fail(f'{rel}: bad tel {href}')
                continue
            path, _, anchor = href.partition('#')
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path)) if path else rel
            if path.endswith('/'):
                target = 'index.html' if target == '.' else target + '/index.html'
            if target not in ids:
                fail(f'{rel}: link to missing page {href}')
            elif anchor and anchor not in ids[target]:
                fail(f'{rel}: link to missing anchor {href}')

    # ---- language links keep you on the same page ----
    for rel in ('index.html', 'zh/honeycomb-aluminium-cabinet.html', 'ms/singapore-hdb-kitchen-cabinet-pipes-beams.html'):
        name = posixpath.basename(rel)
        for lang, label in (('en', 'English'), ('zh', '中文'), ('ms', 'Malay')):
            pg.goto(f'{BASE}/vivien-site/{rel}')
            pg.click(f'.lang a:has-text("{label}")')
            pg.wait_for_load_state('load')
            want = f'/vivien-site/{"" if lang == "en" else lang + "/"}{"" if name == "index.html" else name}'
            if not pg.url.endswith(want) or pg.evaluate('document.documentElement.lang').split('-')[0] != lang:
                fail(f'{rel}: {label} link went to {pg.url}')
    # service card + back link (English)
    pg.goto(f'{BASE}/vivien-site/index.html')
    pg.click('a.card >> nth=0')
    pg.wait_for_load_state('load')
    if not pg.url.endswith('/vivien-site/honeycomb-aluminium-cabinet.html'):
        fail(f'English service card went to {pg.url}')
    pg.click('a.back')
    pg.wait_for_load_state('load')
    if not pg.url.endswith('/vivien-site/#services'):
        fail(f'English back link went to {pg.url}')

    # ---- form -> WhatsApp (English page) ----
    pg.goto(f'{BASE}/vivien-site/index.html#appointment')
    pg.click('#apf button[type=submit]')
    if 'name' not in pg.inner_text('#aps').lower():
        fail(f'form: empty name message is "{pg.inner_text("#aps")}"')
    pg.fill('#a1', 'Test Name')
    pg.fill('#a2', '0123456789')
    pg.select_option('#a3', 'Singapore')
    pg.fill('#a4', 'HDB kitchen')
    with ctx.expect_page() as pop:
        pg.click('#apf button[type=submit]')
    u = pop.value.url
    if 'Singapore' not in u or ('wa.me' not in u and 'whatsapp' not in u):
        fail(f'form popup url {u}')
    pop.value.close()

    # ---- English is first and the default ----
    for rel in ('index.html', 'zh/index.html', 'ms/kitchen-worktop-colour-guide.html'):
        pg.goto(f'{BASE}/vivien-site/{rel}')
        order = pg.eval_on_selector_all('header .lang a', 'es => es.map(e => e.textContent.trim())')
        if order != ['English', '中文', 'Malay']:
            fail(f'{rel}: language order {order}')
    pg.goto(f'{BASE}/vivien-site/index.html')
    if pg.evaluate('document.documentElement.lang') != 'en':
        fail('home page at / is not English')
    pg2 = ctx.new_page(); pg2.route('https://movakd.com/**', lambda r: r.fulfill(body='ok'))
    pg2.goto(f'{BASE}/vivien-site/en/kitchen-layout-workflow-planning.html#x'); pg2.wait_for_timeout(300)
    if pg2.url != 'https://movakd.com/kitchen-layout-workflow-planning.html#x':
        fail(f'old /en/ address redirected to {pg2.url}')
    pg2.close()
    ctx2 = br.new_context(); p3 = ctx2.new_page(); p3.goto(f'{BASE}/vivien-kitchen.html'); p3.wait_for_timeout(200)
    if p3.evaluate('document.documentElement.lang') != 'en':
        fail('single file does not open in English')
    ctx2.close()

    # ---- portfolio filter + lightbox ----
    pg.goto(f'{BASE}/vivien-site/ms/index.html')
    pg.click('.tab[data-f="euro"]')
    vis = pg.eval_on_selector_all('.mi', 'es => es.filter(e => !e.hidden).length')
    if vis != 5:
        fail(f'portfolio euro filter shows {vis} items')
    pg.click('.mi:not([hidden]) >> nth=0')
    if pg.is_hidden('#lb'):
        fail('lightbox did not open')
    pg.keyboard.press('ArrowRight')
    if '2 / 5' not in pg.inner_text('#lbt'):
        fail(f'lightbox arrow: {pg.inner_text("#lbt")}')
    pg.keyboard.press('Escape')
    if not pg.is_hidden('#lb'):
        fail('lightbox Esc did not close')

    # ---- single-file hash routes ----
    pg.goto(f'{BASE}/vivien-kitchen.html#sg')
    if not pg.is_hidden('#top') or pg.is_hidden('#sg'):
        fail('single file: #sg route did not show the article')
    pg.click('#sg .lg[data-l="en"] a.back')
    pg.wait_for_timeout(200)
    if pg.is_hidden('#top'):
        fail('single file: back link did not return home')
    pg.goto(f'{BASE}/vivien-kitchen.html')
    pg.click('a.tag[href="#jb"]')
    pg.wait_for_timeout(300)
    if pg.is_hidden('#jb'):
        fail('single file: About pill #jb did not open the article')
    br.close()

srv.shutdown()
print(f'\n{len(pages)} pages + single file tested. ' + (f'{len(fails)} failure(s)' if fails else 'All browser checks passed.'))
sys.exit(1 if fails else 0)
