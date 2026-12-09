"""Build the Vivien Aluminium Kitchen website from src/.

    py tools/build.py

Edit files in src/ (page.html, assets/*.css|js, images/), then run this. It writes:
  vivien-site/           multi-page site to upload (index.html + one page per article)
  vivien-kitchen.html    single-file version (images embedded, articles open by #hash)
  vivien-site.zip        zip of vivien-site/
and runs the content checks (JSON-LD, FAQ sync, banned words, untranslated Chinese).
"""
import base64, datetime, html, json, mimetypes, os, re, shutil, sys, zipfile
from html.parser import HTMLParser

# ---- change this ONE line when the domain is final ----
DOMAIN = 'https://www.YOUR-DOMAIN.com'

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'vivien-site')
TODAY = datetime.date.today().isoformat()
PUBLISHED = '2026-12-09'

ARTICLES = [
    ('honeycomb', 'honeycomb-aluminium-cabinet.html',
     'Honeycomb Aluminium Kitchen Cabinet Johor Bahru｜蜂巢铝橱柜为什么更适合马来西亚厨房',
     'Why honeycomb aluminium kitchen cabinets suit humid Malaysian kitchens: waterproof, termite-proof and formaldehyde-free. A guide from Vivien Aluminium Kitchen, Johor Bahru and Singapore.'),
    ('bespoke', 'bespoke-kitchen-cabinet-guide.html',
     'Custom Kitchen Cabinet Guide for First-Time Renovators JB｜装修小白定制指南',
     'First time renovating a kitchen in Johor Bahru or Singapore? What to prepare, the usual process and common mistakes when ordering bespoke kitchen cabinets.'),
    ('layout', 'kitchen-layout-workflow-planning.html',
     'Kitchen Layout & Workflow Planning Johor Bahru｜厨房动线规划',
     'Plan a kitchen that works: the work triangle, storage where you use it, lighting and sockets. A practical layout guide for Johor Bahru and Singapore homes.'),
    ('worktop', 'kitchen-worktop-colour-guide.html',
     'Kitchen Worktop & Cabinet Colour Guide JB｜台面与颜色怎么搭',
     'How to choose a kitchen worktop material and cabinet colours that stay timeless, with safe colour formulas. A guide for Johor Bahru and Singapore homeowners.'),
    ('jb', 'johor-bahru-overseas-homeowner-kitchen-cabinet.html',
     'Kitchen Cabinets for Foreign Buyers in Johor Bahru｜外国人新山买房装修橱柜',
     'Bought property in Johor Bahru from overseas? How a direct-factory kitchen cabinet company handles remote design, clear quotes and installation for foreign owners.'),
    ('sg', 'singapore-hdb-kitchen-cabinet-pipes-beams.html',
     'HDB Kitchen Cabinet Singapore: Beams, Gas & Water Pipes｜新加坡 HDB 橱柜',
     'Designing HDB kitchen cabinets in Singapore around beams, gas pipes and water pipes: measure first, hide pipes while leaving access panels, use water-resistant material.'),
    ('cus', 'custom-cabinet-wardrobe-shoe-tv-vanity.html',
     'Custom Wardrobe, Shoe Cabinet, TV Console & Vanity JB｜新山全屋定制橱柜',
     'Whole-home custom cabinets in Johor Bahru planned to your budget: kitchen, wardrobe, shoe cabinet, TV console and vanity in honeycomb aluminium. Singapore owners welcome.'),
]
FILE = {a[0]: a[1] for a in ARTICLES}
BANNED = [r'Melaka', r'Malacca', r'马六甲', r'Kuala Lumpur', r'吉隆坡', r'\bKL\b', r'Seremban', r'芙蓉']


def read(p):
    return open(os.path.join(SRC, p), encoding='utf-8').read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def load_T():
    js = read('assets/i18n.js')
    body = js[js.index('{'):js.rindex('}') + 1]
    pairs = json.loads(body, object_pairs_hook=lambda p: p)
    keys = [k for k, _ in pairs]
    dup = {k for k in keys if keys.count(k) > 1}
    return dict(pairs), dup


page = read('page.html').replace('{{DOMAIN}}', DOMAIN)
T, T_DUPS = load_T()
header = re.search(r'<header>.*?</header>', page, re.S).group(0)
footer = re.search(r'<footer>.*?</footer>', page, re.S).group(0)
articles_block = re.search(r'\n<div id="articles">.*?\n</div>\n', page, re.S).group(0)
art_html = {m.group(1): m.group(0) for m in re.finditer(r'<article class="art" id="(\w+)" hidden>.*?</article>', page, re.S)}
assert set(art_html) == set(FILE), f'articles in page.html {sorted(art_html)} != build list {sorted(FILE)}'


def link_files(s):
    """#honeycomb -> honeycomb-aluminium-cabinet.html"""
    for k, f in FILE.items():
        s = s.replace(f'href="#{k}"', f'href="{f}"')
    return s


def to_home(s):
    """Same-page anchors -> links back to the home page (for article pages)."""
    s = link_files(s)
    s = s.replace('href="#top"', 'href="index.html"')
    return re.sub(r'href="#(\w+)"', r'href="index.html#\1"', s)


# ---------------- home page ----------------
index = link_files(page.replace(articles_block, '\n'))

# ---------------- article pages ----------------
HEAD_ART = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="MY-01"><meta name="geo.placename" content="Iskandar Puteri, Johor Bahru, Johor, Malaysia">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Vivien Aluminium Kitchen"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{img}"><meta property="og:locale" content="zh_CN"><meta property="og:locale:alternate" content="en_MY"><meta property="og:locale:alternate" content="ms_MY">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld_article}</script>
<script type="application/ld+json">{ld_crumb}</script>
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
'''


def strip_tags(x):
    return html.unescape(re.sub(r'<[^>]+>', '', x)).strip()


def article_page(aid, fname, title, desc):
    a = art_html[aid]
    heads = re.findall(r'<div class="lg" data-l="(\w+)"><a class="back" href="([^"]+)">(.*?)</a><h2 class="at">(.*?)</h2><p class="lede">(.*?)</p></div>', a)
    assert len(heads) == 3, aid
    first = re.search(r'(<div class="lg" data-l="zh"><a class="back".*?</div><div class="lg" data-l="en">.*?</div><div class="lg" data-l="ms">.*?</div>)', a, re.S).group(1)
    backs = ''.join(f'<div class="lg" data-l="{l}"><a class="back" href="{href}">{txt}</a></div>' for l, href, txt, _, _ in heads)
    h1 = '<h1 class="at">' + ''.join(f'<span class="lg" data-l="{l}">{t}</span>' for l, _, _, t, _ in heads) + '</h1>'
    ledes = ''.join(f'<div class="lg" data-l="{l}"><p class="lede">{p}</p></div>' for l, _, _, _, p in heads)
    a = a.replace(first, backs + h1 + ledes).replace(' hidden>', '>', 1)
    a = to_home(a)
    url = f'{DOMAIN}/{fname}'
    img = re.search(r'<img class="aimg" src="([^"]+)"', a).group(1)
    titles = {l: strip_tags(t) for l, _, _, t, _ in heads}
    ld_article = {
        '@context': 'https://schema.org', '@type': 'Article',
        'headline': titles['en'][:110], 'alternativeHeadline': titles['zh'],
        'description': desc, 'inLanguage': ['zh', 'en', 'ms'],
        'image': f'{DOMAIN}/{img}', 'datePublished': PUBLISHED, 'dateModified': TODAY,
        'mainEntityOfPage': url,
        'author': {'@type': 'Organization', 'name': 'Vivien Aluminium Kitchen (CM Kitchen Design)', 'url': f'{DOMAIN}/'},
        'publisher': {'@type': 'Organization', 'name': 'Vivien Aluminium Kitchen (CM Kitchen Design)',
                      'logo': {'@type': 'ImageObject', 'url': f'{DOMAIN}/images/logo-cm-kitchen-design.png'}},
        'about': {'@type': 'HomeAndConstructionBusiness', 'name': 'Vivien Aluminium Kitchen (CM Kitchen Design)',
                  'telephone': '+60187711702',
                  'address': {'@type': 'PostalAddress', 'streetAddress': '121, Jalan Sentral 24, Taman Nusa Sentral',
                              'addressLocality': 'Iskandar Puteri', 'addressRegion': 'Johor', 'postalCode': '79100', 'addressCountry': 'MY'}},
    }
    ld_crumb = {
        '@context': 'https://schema.org', '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{DOMAIN}/'},
            {'@type': 'ListItem', 'position': 2, 'name': titles['en'], 'item': url},
        ]}
    esc = lambda x: html.escape(x, quote=True)
    out = HEAD_ART.format(title=esc(title), desc=esc(desc), url=url, img=f'{DOMAIN}/{img}',
                          ld_article=json.dumps(ld_article, ensure_ascii=False),
                          ld_crumb=json.dumps(ld_crumb, ensure_ascii=False))
    out += to_home(header) + '\n<main id="top">\n' + a + '\n</main>\n' + to_home(footer)
    out += '\n<a class="fab" id="fab" href="index.html#appointment">预约咨询</a>\n'
    out += '<script src="assets/i18n.js"></script>\n<script src="assets/site.js"></script>\n</body>\n</html>\n'
    return out


# ---------------- single-file version ----------------
def inline_all(s):
    s = s.replace('<link rel="stylesheet" href="assets/site.css">', '<style>\n' + read('assets/site.css') + '</style>')
    s = s.replace('<script src="assets/i18n.js"></script>', '<script>\n' + read('assets/i18n.js') + '</script>')
    s = s.replace('<script src="assets/site.js"></script>', '<script>\n' + read('assets/site.js') + '</script>')
    cache = {}

    def data_uri(m):
        p = m.group(2)
        if p not in cache:
            mt = mimetypes.guess_type(p)[0]
            cache[p] = f'data:{mt};base64,' + base64.b64encode(open(os.path.join(SRC, p), 'rb').read()).decode()
        return m.group(1) + cache[p]
    return re.sub(r'(src="|url\()(images/[\w.-]+)', data_uri, s)


single = inline_all(page)

# ---------------- write site ----------------
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(os.path.join(SRC, 'images'), os.path.join(OUT, 'images'))
os.makedirs(os.path.join(OUT, 'assets'))
for f in ('site.css', 'site.js', 'i18n.js'):
    shutil.copy(os.path.join(SRC, 'assets', f), os.path.join(OUT, 'assets', f))
write(os.path.join(OUT, 'index.html'), index)
pages = {'index.html': index}
for aid, fname, title, desc in ARTICLES:
    pages[fname] = article_page(aid, fname, title, desc)
    write(os.path.join(OUT, fname), pages[fname])
write(os.path.join(ROOT, 'vivien-kitchen.html'), single)

urls = [f'{DOMAIN}/'] + [f'{DOMAIN}/{a[1]}' for a in ARTICLES]
write(os.path.join(OUT, 'sitemap.xml'),
      '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
      ''.join(f'  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n' for u in urls) + '</urlset>\n')
bots = ['Googlebot', 'Bingbot', 'GPTBot', 'ClaudeBot', 'PerplexityBot', 'Google-Extended']
write(os.path.join(OUT, 'robots.txt'),
      ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in bots) + f'User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n')

faq = re.findall(r'<details class="fa"[^>]*><summary>(.*?)</summary><p>(.*?)</p></details>', page)
en = lambda zh: T.get(zh, [zh])[0]
llms = f'''# Vivien Aluminium Kitchen (CM Kitchen Design)

> Direct-factory honeycomb aluminium kitchen cabinet company in Johor Bahru, Malaysia (Vivien 铝橱设计). Bespoke design, fabrication and installation by our own team. Serves Johor Bahru first and Singapore second.

## Key facts
- Business: Vivien Aluminium Kitchen (Vivien 铝橱设计), also CM Kitchen Design
- Designer: Vivien, professional kitchen designer based in Johor Bahru
- Showroom (by appointment only): CM Kitchen Design, 121, Jalan Sentral 24, Taman Nusa Sentral, 79100 Iskandar Puteri, Johor, Malaysia
- Phone / WhatsApp: +60 18-771 1702 (https://wa.me/60187711702)
- Service area: Johor (Johor Bahru, Iskandar Puteri, Kulai, Pekan Nanas, Gelang Patah) and Singapore
- Award: Nanyang Emerging Icon Award 2026. Over 20 years of passion. Mission: create value. Values: integrity and responsibility.
- Materials: quality honeycomb aluminium in many colours, wood-grain finishes, waterproof, durable, easy to clean, formaldehyde-free, termite-proof
- Also customises wardrobes, shoe cabinets, TV consoles and vanities as whole-home planning to budget
- Brands carried: pio, Blum, Silestone, Dekton
- Free first consultation and free first design suggestion. Quotes are transparent; there is no fixed price.
- Customers: different races; from Europe, Singapore, China and elsewhere, including overseas owners buying homes in Johor Bahru

## Pages
- [Home]({DOMAIN}/): services, portfolio, customer reviews, FAQ, booking
''' + ''.join(f'- [{strip_tags(re.search(r"<h2 class=\"at\">(.*?)</h2>", art_html[a[0]].split("data-l=\"en\"")[1]).group(1))}]({DOMAIN}/{a[1]})\n' for a in ARTICLES) + '''
## Frequently asked questions
''' + ''.join(f'- {en(q)}\n' for q, _ in faq) + f'''
## Social
- Facebook: https://www.facebook.com/profile.php?id=61568703590714
- Instagram: https://www.instagram.com/vivien_cmkitchendesign
- TikTok: https://www.tiktok.com/@vivien.ng97 and https://www.tiktok.com/@vivien_kabinet_dapur
- Xiaohongshu: https://xhslink.com/m/8Ccw0tJqpbk
'''
write(os.path.join(OUT, 'llms.txt'), llms)
shutil.copy(os.path.join(SRC, 'SEO-AEO-GEO-checklist.md'), os.path.join(OUT, 'SEO-AEO-GEO-checklist.md'))

# ---------------- checks ----------------
problems = []
CJK = re.compile(r'[㐀-鿿＀-￯　-〿]')
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class I18nCheck(HTMLParser):
    """Static version of what site.js does: every Chinese text node outside a zh block must be a dictionary key."""
    def __init__(self, name):
        super().__init__(convert_charrefs=True)
        self.name, self.stack = name, []

    def ctx(self):
        for tag, lg in reversed(self.stack):
            if tag in ('script', 'style', 'head', 'title'):
                return 'skip'
            if lg:
                return lg
        return 'shared'

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        lg = a.get('data-l') if 'lg' in cls else ('zh' if 'zh' in cls else None)
        c = self.ctx()
        if c not in ('skip', 'zh'):
            for at in ('alt', 'aria-label'):
                v = a.get(at)
                if v and CJK.search(v):
                    v2 = v[len('观看视频：'):] if v.startswith('观看视频：') else v
                    if c in ('en', 'ms') or v2 not in T:
                        problems.append(f'{self.name}: untranslated {at}="{v}"')
        if tag not in VOID:
            self.stack.append((tag, lg))

    def handle_endtag(self, tag):
        while self.stack:
            if self.stack.pop()[0] == tag:
                break

    def handle_data(self, data):
        c, k = self.ctx(), data.strip()
        if not k or c in ('skip', 'zh') or not CJK.search(k) or k == '中文':
            return
        if c in ('en', 'ms') or k not in T:
            problems.append(f'{self.name}: untranslated text [{c}] "{k[:60]}"')


for name, s in list(pages.items()) + [('vivien-kitchen.html(source)', page)]:
    I18nCheck(name).feed(s)
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(m.group(1))
        except ValueError as e:
            problems.append(f'{name}: JSON-LD does not parse: {e}')
    body = re.sub(r'<script>.*?</script>', '', s, flags=re.S)
    for b in BANNED:
        if re.search(b, body):
            problems.append(f'{name}: banned word {b}')
    if name != 'index.html' and not name.startswith('vivien-kitchen'):
        main = re.search(r'<main.*?</main>', s, re.S).group(0)
        if re.search(r'Silestone|Dekton', main):
            problems.append(f'{name}: Silestone/Dekton inside article')
    if not name.startswith('vivien-kitchen') and s.count('<h1') != 1:
        problems.append(f'{name}: has {s.count("<h1")} <h1> elements')
    for href in re.findall(r'href="([\w.-]+\.html)(?:#\w+)?"', s):
        if href not in pages:
            problems.append(f'{name}: broken link {href}')
    for ref in set(re.findall(r'(?:src="|url\()(images/[\w.-]+)', s)):
        if not os.path.exists(os.path.join(OUT, ref)):
            problems.append(f'{name}: missing image {ref}')
for art in art_html.values():
    if re.search(r'Silestone|Dekton', art):
        problems.append('article contains Silestone/Dekton')
for m in re.finditer(r'href="#(\w+)"', index):
    if f'id="{m.group(1)}"' not in index:
        problems.append(f'index.html: anchor #{m.group(1)} has no target')

ld_faq = next(j for j in (json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S))
              if j.get('@type') == 'FAQPage')
ld_pairs = [(q['name'], q['acceptedAnswer']['text']) for q in ld_faq['mainEntity']]
vis_pairs = [(html.unescape(q), html.unescape(a)) for q, a in faq]
if ld_pairs != vis_pairs:
    for i, (x, y) in enumerate(zip(ld_pairs, vis_pairs)):
        if x != y:
            problems.append(f'FAQ JSON-LD differs from visible FAQ at #{i + 1}: {x[0][:30]}')
    if len(ld_pairs) != len(vis_pairs):
        problems.append(f'FAQ count: JSON-LD {len(ld_pairs)} vs visible {len(vis_pairs)}')
if T_DUPS:
    problems.append(f'duplicate dictionary keys: {sorted(T_DUPS)}')

# ---------------- zip ----------------
zp = os.path.join(ROOT, 'vivien-site.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for dp, _, fs in os.walk(OUT):
        for f in fs:
            full = os.path.join(dp, f)
            z.write(full, os.path.relpath(full, ROOT))

print(f'Built {len(pages)} pages, {len(faq)} FAQs, single file {os.path.getsize(os.path.join(ROOT, "vivien-kitchen.html")) // 1024} KB, zip {os.path.getsize(zp) // 1024} KB')
if problems:
    print('PROBLEMS:')
    for p in problems:
        print(' -', p)
    sys.exit(1)
print('All checks passed.')
