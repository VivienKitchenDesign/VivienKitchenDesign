"""Browser test (Playwright + Chromium).   py tools/test_site.py [screenshot-dir]

Checks every page of vivien-site/ and the single-file version at 390px and 1280px in
中文 / English / Malay: console errors, horizontal scroll, Chinese left visible in EN/MS,
internal links and anchors, wa.me links, language memory, form -> WhatsApp, lightbox, hash routes.
"""
import functools, http.server, os, re, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'vivien-site')
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
CJK = re.compile(r'[㐀-鿿]')
fails = []


def fail(msg):
    fails.append(msg)
    print('FAIL', msg)


handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}'
pages = ['index.html'] + sorted(f for f in os.listdir(SITE) if f.endswith('.html') and f != 'index.html')
singles = ['', '#honeycomb', '#bespoke', '#layout', '#worktop', '#jb', '#sg', '#cus']

VISIBLE_CJK = '''() => {
  const out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const t = n.nodeValue.trim(), el = n.parentElement;
    if (!t || !/[\\u3400-\\u9fff]/.test(t) || t === '中文') continue;
    if (el.closest('script,style')) continue;
    const r = el.getClientRects();
    if (!r.length || getComputedStyle(el).visibility === 'hidden') continue;
    out.push(t.slice(0, 50));
  }
  document.querySelectorAll('img[alt],[aria-label]').forEach(e => {
    const v = e.getAttribute('alt') || e.getAttribute('aria-label');
    if (v && /[\\u3400-\\u9fff]/.test(v) && e.getClientRects().length) out.push('@' + v.slice(0, 40));
  });
  return out;
}'''

with sync_playwright() as p:
    br = p.chromium.launch()
    for width in (390, 1280):
        ctx = br.new_context(viewport={'width': width, 'height': 860}, reduced_motion='reduce')
        pg = ctx.new_page()
        errors = []
        pg.on('console', lambda m: m.type == 'error' and errors.append(m.text))
        pg.on('pageerror', lambda e: errors.append(str(e)))
        targets = [(f'{BASE}/vivien-site/{f}', f) for f in pages] + [(f'{BASE}/vivien-kitchen.html{h}', 'single' + h) for h in singles]
        for url, name in targets:
            for lang in ('zh', 'en', 'ms'):
                errors.clear()
                pg.goto('about:blank')
                pg.goto(url, wait_until='load')
                pg.click(f'.lang button[data-l="{lang}"]')
                pg.wait_for_timeout(150)
                tag = f'{name} @{width} {lang}'
                if pg.evaluate('document.documentElement.lang').split('-')[0] != lang:
                    fail(f'{tag}: html lang not switched')
                sw = pg.evaluate('[document.documentElement.scrollWidth, document.documentElement.clientWidth]')
                if sw[0] > sw[1] + 1:
                    wide = pg.evaluate('''() => [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1 && e.getClientRects().length).slice(0,5).map(e => e.tagName + '.' + e.className)''')
                    fail(f'{tag}: horizontal scroll {sw} {wide}')
                if lang != 'zh':
                    left = pg.evaluate(VISIBLE_CJK)
                    if left:
                        fail(f'{tag}: Chinese visible: {left[:6]}')
                if errors:
                    fail(f'{tag}: console errors {errors[:3]}')
                if SHOTS and width == 390 and lang == 'en' and name in ('index.html', 'johor-bahru-overseas-homeowner-kitchen-cabinet.html'):
                    pg.screenshot(path=os.path.join(SHOTS, f'{name}-{width}-{lang}.png'), full_page=True)
                if SHOTS and width == 1280 and lang == 'zh' and name in ('index.html', 'singapore-hdb-kitchen-cabinet-pipes-beams.html'):
                    pg.screenshot(path=os.path.join(SHOTS, f'{name}-{width}-{lang}.png'), full_page=True)
        ctx.close()

    # ---- links, anchors, wa.me ----
    ctx = br.new_context(viewport={'width': 1280, 'height': 860})
    pg = ctx.new_page()
    ids = {}
    for f in pages:
        pg.goto(f'{BASE}/vivien-site/{f}')
        ids[f] = set(pg.eval_on_selector_all('[id]', 'es => es.map(e => e.id)'))
    for f in pages:
        pg.goto(f'{BASE}/vivien-site/{f}')
        for href in pg.eval_on_selector_all('a[href]', 'es => es.map(e => e.getAttribute("href"))'):
            if href.startswith('http'):
                if 'wa.me' in href and not href.startswith('https://wa.me/60187711702'):
                    fail(f'{f}: bad WhatsApp link {href}')
                continue
            if href.startswith('tel:'):
                if href != 'tel:+60187711702':
                    fail(f'{f}: bad tel {href}')
                continue
            path, _, anchor = href.partition('#')
            target = path or f
            if target not in ids:
                fail(f'{f}: link to missing page {href}')
            elif anchor and anchor not in ids[target]:
                fail(f'{f}: link to missing anchor {href}')
    # language memory across pages
    pg.goto(f'{BASE}/vivien-site/index.html')
    pg.click('.lang button[data-l="ms"]')
    pg.click('a.card >> nth=0')
    pg.wait_for_load_state('load')
    if pg.evaluate('document.documentElement.lang') != 'ms':
        fail('language choice not remembered on article page')
    if not pg.url.endswith('honeycomb-aluminium-cabinet.html'):
        fail(f'first service card went to {pg.url}')
    pg.click('.lg[data-l="ms"] a.back')
    pg.wait_for_load_state('load')
    if '#services' not in pg.url:
        fail(f'back link went to {pg.url}')
    pg.click('.lang button[data-l="zh"]')
    # form -> WhatsApp
    pg.goto(f'{BASE}/vivien-site/index.html#appointment')
    pg.click('#apf button[type=submit]')
    if not pg.inner_text('#aps'):
        fail('form: empty name gives no message')
    pg.fill('#a1', 'Test Name')
    pg.fill('#a2', '0123456789')
    pg.select_option('#a3', 'Singapore')
    pg.fill('#a4', 'HDB kitchen')
    with ctx.expect_page() as pop:
        pg.click('#apf button[type=submit]')
    u = pop.value.url
    if not (u.startswith('https://wa.me/60187711702') or 'whatsapp' in u or 'wa.me' in u) or ('Singapore' not in u and 'Singapore' not in pop.value.url):
        fail(f'form popup url {u}')
    pop.value.close()
    # lightbox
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
    # single-file hash routes
    pg.goto(f'{BASE}/vivien-kitchen.html#sg')
    if not pg.is_hidden('#top') or pg.is_hidden('#sg'):
        fail('single file: #sg route did not show the article')
    pg.click('#sg .lg[data-l="zh"] a.back')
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
print(f'\n{len(fails)} failure(s)' if fails else '\nAll browser checks passed.')
sys.exit(1 if fails else 0)
