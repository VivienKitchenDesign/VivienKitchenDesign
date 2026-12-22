"""Build the Vivien Kitchen Design website from src/.

    py tools/build.py

Edit files in src/ (page.html, assets/*, images/), then run this. It writes:
  vivien-site/           site to upload:
      index.html + 7 article pages   中文 (root)
      en/ ...                        English  (same file names)
      ms/ ...                        Bahasa Malaysia (same file names)
  vivien-kitchen.html    single-file version (images embedded, JS language switch, articles open by #hash)
  vivien-site.zip        zip of vivien-site/
and runs the content checks (JSON-LD, FAQ sync, banned words, untranslated Chinese, links).
Each language page has its text already in the HTML (no JavaScript needed), its own title,
description, canonical URL and JSON-LD, and hreflang links to the other two versions.
"""
import base64, datetime, html, json, mimetypes, os, posixpath, re, shutil, sys, zipfile
from html.parser import HTMLParser
from urllib.parse import quote

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from projects import PROJECTS   # customer project pages (tools/projects.py)

# ---- change this ONE line when the domain is final ----
DOMAIN = 'https://movakd.com'

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'vivien-site')
PROJECTS_PUBLISHED = '2026-12-21'   # both project pages and their videos went live on this day
TODAY = datetime.date.today().isoformat()
PUBLISHED = '2026-12-09'
GBP = 'https://share.google/V02xVsikqAYp1PIn1'

LANGS = ['en', 'zh', 'ms']                       # English is the main language at the root; Chinese in /zh/, Malay in /ms/
DIR = {'en': '', 'zh': 'zh/', 'ms': 'ms/'}
MAIN = 'en'
HTML_LANG = {'zh': 'zh-CN', 'en': 'en', 'ms': 'ms'}
HREFLANG = {'zh': 'zh', 'en': 'en', 'ms': 'ms'}
OG_LOCALE = {'zh': 'zh_CN', 'en': 'en_MY', 'ms': 'ms_MY'}
LABEL = {'zh': '中文', 'en': 'English', 'ms': 'Malay'}
IX = {'en': 0, 'ms': 1}
HOME_NAME = {'zh': '首页', 'en': 'Home', 'ms': 'Laman Utama'}
HOME_DESC = {
    'zh': 'Vivien Kitchen Design（Vivien 铝橱设计）：新山直营工厂蜂巢铝橱柜，木纹质感，防水、耐用、不怕白蚁、不含甲醛。服务新山与新加坡，免费咨询与第一版设计建议。',
    'en': 'Vivien Kitchen Design: direct-factory honeycomb aluminium kitchen cabinets in Johor Bahru, with a wood-grain feel, waterproof, termite-proof and formaldehyde-free. Serving Johor Bahru and Singapore. Free consultation.',
    'ms': 'Vivien Kitchen Design (CM Kitchen Design): kabinet dapur aluminium honeycomb kilang terus di Johor Bahru, rasa urat kayu, kalis air, tahan anai-anai dan bebas formaldehid. Melayani Johor Bahru dan Singapura. Konsultasi percuma.',
}

# (route id, file name, English SEO title, English meta description)
ARTICLES = [
    ('honeycomb', 'honeycomb-aluminium-cabinet.html',
     'Honeycomb Aluminium Kitchen Cabinet Johor Bahru',
     'Why honeycomb aluminium kitchen cabinets suit humid Malaysian kitchens: waterproof, termite-proof and formaldehyde-free. A guide from Vivien Kitchen Design, Johor Bahru and Singapore.'),
    ('bespoke', 'bespoke-kitchen-cabinet-guide.html',
     'Custom Kitchen Cabinet Guide for First-Time Renovators JB',
     'First time renovating a kitchen in Johor Bahru or Singapore? What to prepare, the usual process and common mistakes when ordering bespoke kitchen cabinets.'),
    ('layout', 'kitchen-layout-workflow-planning.html',
     'Kitchen Layout & Workflow Planning Johor Bahru',
     'Plan a kitchen that works: the work triangle, storage where you use it, lighting and sockets. A practical layout guide for Johor Bahru and Singapore homes.'),
    ('worktop', 'kitchen-worktop-colour-guide.html',
     'Kitchen Worktop & Cabinet Colour Guide JB',
     'How to choose a kitchen worktop material and cabinet colours that stay timeless, with safe colour formulas. A guide for Johor Bahru and Singapore homeowners.'),
    ('jb', 'johor-bahru-overseas-homeowner-kitchen-cabinet.html',
     'Kitchen Cabinets for Foreign Buyers in Johor Bahru',
     'Bought property in Johor Bahru from overseas? How a direct-factory kitchen cabinet company handles remote design, clear quotes and installation for foreign owners.'),
    ('sg', 'singapore-hdb-kitchen-cabinet-pipes-beams.html',
     'HDB Kitchen Cabinet Singapore: Beams, Gas & Water Pipes',
     'Designing HDB kitchen cabinets in Singapore around beams, gas pipes and water pipes: measure first, hide pipes while leaving access panels, use water-resistant material.'),
    ('cus', 'custom-cabinet-wardrobe-shoe-tv-vanity.html',
     'Custom Wardrobe, Shoe Cabinet, TV Console & Vanity JB',
     'Whole-home custom cabinets in Johor Bahru planned to your budget: kitchen, wardrobe, shoe cabinet, TV console and vanity in honeycomb aluminium. Singapore owners welcome.'),
]
FILE = {a[0]: a[1] for a in ARTICLES}

# Search titles (shown in Google, kept short so they are not cut off) and descriptions, per language.
# English descriptions are in ARTICLES; titles get " | Vivien Kitchen Design" added.
SEO = {
    'honeycomb': {'en': 'Honeycomb Aluminium Kitchen Cabinets JB', 'ms': 'Kabinet Dapur Aluminium Honeycomb JB',
                  'zh': '新山蜂巢铝橱柜：为什么更适合马来西亚厨房',
                  'ms_d': 'Mengapa kabinet dapur aluminium honeycomb sesuai untuk dapur Malaysia yang lembap: kalis air, tahan anai-anai dan bebas formaldehid. Panduan dari Vivien Kitchen Design, Johor Bahru.',
                  'zh_d': '为什么蜂巢铝橱柜更适合马来西亚潮湿的厨房？防水、不怕白蚁、不含甲醛。新山 Vivien Kitchen Design 带你认识它的结构、优点和选购重点。'},
    'bespoke': {'en': 'First-Time Kitchen Cabinet Guide JB', 'ms': 'Panduan Kabinet Dapur Tersuai untuk Pemula',
                'zh': '第一次装修厨房？新山橱柜定制指南',
                'ms_d': 'Kali pertama mengubah suai dapur di Johor Bahru atau Singapura? Apa yang perlu disediakan, proses biasa dan kesilapan lazim semasa menempah kabinet dapur tersuai.',
                'zh_d': '第一次在新山或新加坡装修厨房？定制橱柜前要准备什么、一般流程怎么走、常见错误有哪些，一篇看懂。'},
    'layout': {'en': 'Kitchen Layout & Workflow Planning JB', 'ms': 'Perancangan Susun Atur Dapur JB',
               'zh': '新山厨房动线规划：煮饭更顺手更省力',
               'ms_d': 'Rancang dapur yang mudah digunakan: segi tiga kerja, simpanan di tempat yang betul, lampu dan soket. Panduan susun atur untuk rumah di Johor Bahru dan Singapura.',
               'zh_d': '让厨房更好用：工作三角、收纳位置、灯光和插座怎么规划。适合新山与新加坡住家的厨房动线指南。'},
    'worktop': {'en': 'Kitchen Worktop & Cabinet Colour Guide', 'ms': 'Panduan Warna Permukaan Meja & Kabinet Dapur',
                'zh': '厨房台面与橱柜配色指南：耐看不过时',
                'ms_d': 'Cara memilih bahan permukaan meja dan warna kabinet dapur yang kekal bergaya, dengan formula warna yang selamat. Panduan untuk pemilik rumah di Johor Bahru dan Singapura.',
                'zh_d': '厨房台面材质和柜门颜色怎么选才耐看不过时？几个安全的配色方向，帮新山和新加坡屋主更有把握地选择。'},
    'jb': {'en': 'Kitchen Cabinets for Foreign Buyers in JB', 'ms': 'Kabinet Dapur untuk Pembeli Asing di JB',
           'zh': '外国人在新山买房：橱柜怎样安心做',
           'ms_d': 'Membeli hartanah di Johor Bahru dari luar negara? Cara syarikat kabinet dapur kilang terus mengurus reka bentuk jarak jauh, sebut harga yang jelas dan pemasangan.',
           'zh_d': '在海外买了新山的房子？直营工厂橱柜公司怎样处理远程设计、清楚报价和安装，让外国屋主也能安心。'},
    'sg': {'en': 'Singapore HDB Kitchen Cabinets: Beams & Pipes', 'ms': 'Kabinet Dapur HDB Singapura: Alang & Paip',
           'zh': '新加坡 HDB 厨房橱柜：横梁与水管怎么设计',
           'ms_d': 'Mereka bentuk kabinet dapur HDB di Singapura di sekitar alang, paip gas dan paip air: ukur dahulu, sembunyikan paip dengan panel akses dan guna bahan kalis air.',
           'zh_d': '新加坡 HDB 厨房常有横梁、煤气管和水管。先测量、把管线藏好并留检修口、选用防水材料，橱柜才整齐好用。'},
    'cus': {'en': 'Custom Wardrobe, Shoe Cabinet & TV Console JB', 'ms': 'Almari Pakaian, Kabinet Kasut & Konsol TV JB',
            'zh': '新山全屋定制：衣柜、鞋柜、电视柜、浴室柜',
            'ms_d': 'Kabinet tersuai seluruh rumah di Johor Bahru mengikut bajet: dapur, almari pakaian, kabinet kasut, konsol TV dan vanity dalam aluminium honeycomb. Pemilik Singapura dialu-alukan.',
            'zh_d': '新山全屋定制，按预算一起规划：厨房、衣柜、鞋柜、电视柜和浴室柜，都可以用蜂巢铝材料量身打造。也欢迎新加坡屋主。'},
}
RELATED = {'zh': '相关文章', 'en': 'Related guides', 'ms': 'Panduan berkaitan'}
FILES = ['index.html'] + [a[1] for a in ARTICLES]
PROJECT_FILES = [p['file'] for p in PROJECTS]
SITE_FILES = FILES + PROJECT_FILES   # everything in the sitemap (projects have no old /en/ address)
BANNED = [r'Melaka', r'Malacca', r'马六甲', r'Kuala Lumpur', r'吉隆坡', r'\bKL\b', r'Seremban', r'芙蓉']
CJK = re.compile(r'[㐀-鿿＀-￯　-〿]')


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
    return dict(pairs), {k for k in keys if keys.count(k) > 1}


def strip_tags(x):
    return html.unescape(re.sub(r'<[^>]+>', '', x)).strip()


def url_of(lang, f):
    return f'{DOMAIN}/{DIR[lang]}' + ('' if f == 'index.html' else f)


page = read('page.html').replace('{{DOMAIN}}', DOMAIN)
T, T_DUPS = load_T()
header = re.search(r'<header>.*?</header>', page, re.S).group(0)
footer = re.search(r'<footer>.*?</footer>', page, re.S).group(0)
articles_block = re.search(r'\n<div id="articles">.*?\n</div>\n', page, re.S).group(0)
art_html = {m.group(1): m.group(0) for m in re.finditer(r'<article class="art" id="(\w+)" hidden>.*?</article>', page, re.S)}
assert set(art_html) == set(FILE), f'articles in page.html {sorted(art_html)} != build list {sorted(FILE)}'
faq = re.findall(r'<details class="fa"[^>]*><summary>(.*?)</summary><p>(.*?)</p></details>', page)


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


# ---------------- language helpers ----------------
def drop_other_langs(s, keep):
    """Remove <div class="lg" data-l="xx"> blocks (with nested divs) and <span class="lg"> for other languages."""
    s = re.sub(r'<span class="lg" data-l="(\w+)">.*?</span>', lambda m: m.group(0) if m.group(1) == keep else '', s, flags=re.S)
    opens = [m for m in re.finditer(r'<div class="lg" data-l="(\w+)">', s) if m.group(1) != keep]
    for m in reversed(opens):
        depth, pos = 0, m.start()
        for t in re.finditer(r'<div\b|</div>', s[m.start():]):
            depth += 1 if t.group(0) == '<div' else -1
            if depth == 0:
                pos = m.start() + t.end()
                break
        s = s[:m.start()] + s[pos:]
    return s


def translate_body(s, lang):
    """Apply the dictionary to text nodes and alt / aria-label, exactly like site.js does in the browser."""
    if lang == 'zh':
        return s
    i, pre = IX[lang], {'en': 'Watch video: ', 'ms': 'Tonton video: '}[lang]
    s = re.sub(r'<span class="tag zh" lang="zh">.*?</span>', '', s, flags=re.S)  # Chinese-only keyword tags

    def text(m):
        raw = html.unescape(m.group(2))
        k = raw.strip()
        if k in T:
            return m.group(1) + html.escape(raw.replace(k, T[k][i]), quote=False) + m.group(3)
        return m.group(0)

    def attr(m):
        v = html.unescape(m.group(2))
        p = ''
        if v.startswith('观看视频：'):
            p, v = pre, v[len('观看视频：'):]
        if v in T:
            v = T[v][i]
        elif p:
            p = '观看视频：'
        return f'{m.group(1)}="{html.escape(p + v, quote=True)}"'

    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>)', s, flags=re.S)
    for n in range(0, len(parts), 2):
        seg = re.sub(r'(>)([^<>]+)(<)', text, parts[n])
        parts[n] = re.sub(r'(alt|aria-label)="([^"]*)"', attr, seg)
    return ''.join(parts)


def lang_switch(lang, f):
    up = '../' if DIR[lang] else ''
    links = []
    for l in LANGS:
        href = (up + DIR[l] + f) if l != lang else f
        cur = ' aria-current="page"' if l == lang else ''
        links.append(f'<a href="{href}" hreflang="{HREFLANG[l]}" lang="{HTML_LANG[l]}"{cur}>{LABEL[l]}</a>')
    return '<div class="lang" role="group" aria-label="Language">' + ''.join(links) + '</div>'


def set_head(s, lang, f, title, desc):
    esc = lambda x: html.escape(x, quote=True)
    url = url_of(lang, f)
    s = re.sub(r'<html lang="[^"]*">', f'<html lang="{HTML_LANG[lang]}">', s, count=1)
    s = re.sub(r'<title>.*?</title>', f'<title>{esc(title)}</title>', s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">', s, count=1)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)}">', s, count=1)
    s = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(desc)}">', s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s, count=1)
    s = re.sub(r'<meta property="og:locale" content="[^"]*">(<meta property="og:locale:alternate" content="[^"]*">)*',
               f'<meta property="og:locale" content="{OG_LOCALE[lang]}">' +
               ''.join(f'<meta property="og:locale:alternate" content="{OG_LOCALE[l]}">' for l in LANGS if l != lang), s, count=1)
    alts = ''.join(f'\n<link rel="alternate" hreflang="{HREFLANG[l]}" href="{url_of(l, f)}">' for l in LANGS)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{url_of(MAIN, f)}">'
    s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">' + alts, s, count=1)
    return s


def localize(s, lang, f, title, desc):
    s = set_head(s, lang, f, title, desc)
    s = re.sub(r'<div class="lang" role="group" aria-label="Language">.*?</div>', lang_switch(lang, f), s, count=1, flags=re.S)
    s = s.replace('<script src="assets/i18n.js"></script>\n', '')
    s = drop_other_langs(s, lang)
    s = translate_body(s, lang)
    # link to folders (/, /zh/, /ms/) rather than .../index.html, so Google sees one address per home page
    s = re.sub(r'href="((?:\.\./)?(?:zh/|ms/)?)index\.html', lambda m: 'href="' + (m.group(1) or './'), s)
    if DIR[lang]:
        s = re.sub(r'(src="|href="|url\(|data-bg="|poster=")(images/|assets/)', r'\1../\2', s)
        s = re.sub(r'srcset="[^"]*"', lambda m: m.group(0).replace('images/', '../images/'), s)
    return s


def first_sentences(text, limit=160):
    parts = re.findall(r'.+?(?:[。！？]|[.!?](?=\s|$))', text) or [text]
    out = ''
    for p in parts:
        if out and len(out + p) > limit:
            break
        out += p
    return out.strip()


# service names for the Service schema (short names; the article titles are longer)
SERVICES = {
    'honeycomb': {'en': 'Honeycomb aluminium kitchen cabinets', 'zh': '蜂巢铝厨房橱柜', 'ms': 'Kabinet dapur aluminium honeycomb'},
    'bespoke': {'en': 'Bespoke kitchen cabinet design', 'zh': '厨房橱柜量身定制设计', 'ms': 'Reka bentuk kabinet dapur tempahan'},
    'layout': {'en': 'Kitchen layout and workflow planning', 'zh': '厨房空间与动线规划', 'ms': 'Perancangan susun atur dan aliran kerja dapur'},
    'worktop': {'en': 'Kitchen worktop and colour selection', 'zh': '厨房台面与配色搭配', 'ms': 'Pemilihan permukaan dan warna dapur'},
    'jb': {'en': 'Kitchen cabinets for overseas homeowners in Johor Bahru', 'zh': '新山海外屋主厨房橱柜', 'ms': 'Kabinet dapur untuk pemilik rumah luar negara di Johor Bahru'},
    'sg': {'en': 'Kitchen cabinets for Singapore HDB homes', 'zh': '新加坡组屋厨房橱柜', 'ms': 'Kabinet dapur untuk rumah HDB Singapura'},
    'cus': {'en': 'Custom wardrobes, shoe cabinets, TV consoles and vanities', 'zh': '定制衣柜、鞋柜、电视柜与浴室柜', 'ms': 'Almari pakaian, kabinet kasut, kabinet TV dan kabinet bilik air tempahan'},
}


def service_ld(aid, f, lang, desc):
    url = url_of(lang, f)
    areas = [{'@type': 'City', 'name': 'Johor Bahru'}, {'@type': 'AdministrativeArea', 'name': 'Johor'}, {'@type': 'Country', 'name': 'Singapore'}]
    return {'@type': 'Service', '@id': url + '#service', 'name': SERVICES[aid][lang], 'serviceType': SERVICES[aid]['en'], 'description': desc, 'url': url,
            'provider': {'@id': f'{DOMAIN}/#business'}, 'areaServed': areas[2:] if aid == 'sg' else areas[:2] if aid == 'jb' else areas}


# ---------------- home pages ----------------
home_src = link_files(page.replace(articles_block, '\n'))
TT = re.search(r'<title>(.*?)</title>', page).group(1)


tr = lambda zh, lang: zh if lang == 'zh' else T[html.unescape(zh)][IX[lang]]
art_title = lambda aid, lang: strip_tags(re.search(r'<h2 class="at">(.*?)</h2>', art_html[aid].split(f'data-l="{lang}"')[1]).group(1))
VIDEOS = re.findall(r'<article class="vc"><a class="vt[^"]*" href="([^"]+)"[^>]*><img src="(images/[^"]+)"[^>]*></a><div class="vi"><span>[^<]*</span><h3>(.*?)</h3><p>(.*?)</p>', page)
assert len(VIDEOS) == 6, f'expected 6 video cards, found {len(VIDEOS)}'


# Facebook posting dates (read from each post on Facebook, 2026-12-18) and project months (from the owner)
VIDEO_DATES = {
    'https://www.facebook.com/reel/1595512624843943': '2026-04-23T11:26:13+00:00',
    'https://www.facebook.com/reel/1204474495082341': '2026-06-20T03:17:08+00:00',
    'https://www.facebook.com/61568703590714/videos/983324377710492/': '2026-04-21T12:14:08+00:00',
}
PROJECT_MONTH = {
    'https://www.facebook.com/reel/1595512624843943': (2023, 11),
    'https://www.facebook.com/reel/1204474495082341': (2025, 11),
    'https://www.facebook.com/61568703590714/videos/983324377710492/': (2025, 12),
}
MONTHS = {'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
          'ms': ['Januari', 'Februari', 'Mac', 'April', 'Mei', 'Jun', 'Julai', 'Ogos', 'September', 'Oktober', 'November', 'Disember']}


def project_note(href, lang):
    if href not in PROJECT_MONTH:
        return ''
    y, mo = PROJECT_MONTH[href]
    return {'zh': f' 项目完成：{y}年{mo}月。', 'en': f' Project completed: {MONTHS["en"][mo - 1]} {y}.',
            'ms': f' Projek siap: {MONTHS["ms"][mo - 1]} {y}.'}[lang]


def tiktok_date(u):
    m = re.search(r'tiktok\.com/.*/video/(\d+)', u)   # TikTok video ids start with the upload time
    return datetime.datetime.fromtimestamp(int(m.group(1)) >> 32, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00') if m else None


def graph_ld(lang):
    """Website, designer (Person), services and customer videos, all linked to the business by @id."""
    home = url_of(lang, 'index.html')
    g = [{'@type': 'WebSite', '@id': f'{DOMAIN}/#website', 'url': f'{DOMAIN}/', 'name': 'Vivien Kitchen Design',
          'inLanguage': [HREFLANG[l] for l in LANGS], 'publisher': {'@id': f'{DOMAIN}/#business'}},
         {'@type': 'Person', '@id': f'{DOMAIN}/#vivien', 'name': 'Vivien', 'jobTitle': 'Kitchen Designer',
          'image': f'{DOMAIN}/images/designer-vivien.jpg', 'url': home + '#about',
          'description': 'Professional kitchen designer based in Johor Bahru (CM Kitchen Design), serving homeowners in Johor and Singapore with bespoke honeycomb aluminium cabinets.',
          'worksFor': {'@id': f'{DOMAIN}/#business'}, 'workLocation': {'@type': 'Place', 'name': 'Johor Bahru, Malaysia'},
          'knowsAbout': ['Honeycomb aluminium kitchen cabinets', 'Kitchen design', 'Kitchen layout planning', 'Kitchen worktop and colour selection'],
          'sameAs': ['https://www.tiktok.com/@vivien.ng97', 'https://www.facebook.com/profile.php?id=61568703590714']},
         {'@type': 'HomeAndConstructionBusiness', '@id': f'{DOMAIN}/#business',
          'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Kitchen cabinet services', 'itemListElement': [
              {'@type': 'Offer', 'itemOffered': service_ld(aid, f, lang, desc if lang == 'en' else SEO[aid][lang + '_d'])}
              for aid, f, _, desc in ARTICLES]}}]
    for href, img, h3, p in VIDEOS:
        if not (tiktok_date(href) or VIDEO_DATES.get(href)):
            continue   # Google needs the real upload date; Facebook dates go in VIDEO_DATES once known
        v = {'@type': 'VideoObject', 'name': tr(h3, lang), 'description': tr(p, lang) + project_note(href, lang), 'thumbnailUrl': f'{DOMAIN}/{img}',
             'embedUrl': re.sub(r'^https://www\.tiktok\.com/@[^/]+/video/(\d+).*', r'https://www.tiktok.com/player/v1/\1', href) if 'tiktok' in href
             else 'https://www.facebook.com/plugins/video.php?href=' + quote(href, safe=''), 'url': href, 'inLanguage': HREFLANG[lang], 'publisher': {'@id': f'{DOMAIN}/#business'}}
        v['uploadDate'] = VIDEO_DATES.get(href) or tiktok_date(href)
        g.append(v)
    return '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@graph': g}, ensure_ascii=False) + '</script>\n'


def home_page(lang):
    title = TT if lang == 'zh' else T[TT][IX[lang]]
    s = localize(home_src, lang, 'index.html', title, HOME_DESC[lang])
    s = s.replace('</head>', graph_ld(lang) + "<script>if(!location.hash)document.documentElement.classList.add('fast')</script>\n</head>", 1)
    if lang != 'zh':
        i = IX[lang]
        ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': lang, 'mainEntity': [
            {'@type': 'Question', 'name': T[html.unescape(q)][i],
             'acceptedAnswer': {'@type': 'Answer', 'text': T[html.unescape(a)][i]}} for q, a in faq]}
        s = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "FAQPage".*?</script>',
                   lambda m: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>', s, count=1, flags=re.S)
    return s


# ---------------- article pages ----------------
HEAD_ART = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>-</title>
<meta name="description" content="-">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="MY-01"><meta name="geo.placename" content="Iskandar Puteri, Johor Bahru, Johor, Malaysia">
<link rel="canonical" href="-">
<meta property="og:type" content="article"><meta property="og:site_name" content="Vivien Kitchen Design"><meta property="og:title" content="-"><meta property="og:description" content="-"><meta property="og:url" content="-"><meta property="og:image" content="{img}"><meta property="og:locale" content="zh_CN">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld_article}</script>
<script type="application/ld+json">{ld_crumb}</script>
<link rel="icon" type="image/png" sizes="32x32" href="images/favicon-32.png"><link rel="apple-touch-icon" href="images/apple-touch-icon.png"><meta name="theme-color" content="#ffffff">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
'''


def article_page(aid, fname, seo_title, desc_en, lang):
    a = art_html[aid]
    heads = re.findall(r'<div class="lg" data-l="(\w+)"><a class="back" href="([^"]+)">(.*?)</a><h2 class="at">(.*?)</h2><p class="lede">(.*?)</p></div>', a)
    assert len(heads) == 3, aid
    first = re.search(r'(<div class="lg" data-l="zh"><a class="back".*?</div><div class="lg" data-l="en">.*?</div><div class="lg" data-l="ms">.*?</div>)', a, re.S).group(1)
    backs = ''.join(f'<div class="lg" data-l="{l}"><a class="back" href="{href}">{txt}</a></div>' for l, href, txt, _, _ in heads)
    h1 = '<h1 class="at">' + ''.join(f'<span class="lg" data-l="{l}">{t}</span>' for l, _, _, t, _ in heads) + '</h1>'
    ledes = ''.join(f'<div class="lg" data-l="{l}"><p class="lede">{p}</p></div>' for l, _, _, _, p in heads)
    byline = {
        'zh': f'<b>作者：Vivien</b><span>CM Kitchen Design 厨房设计师 · 新山</span><span>更新：<time datetime="{TODAY}">{TODAY}</time></span>',
        'en': f'<b>By Vivien</b><span>Kitchen designer, CM Kitchen Design · Johor Bahru</span><span>Updated <time datetime="{TODAY}">{TODAY}</time></span>',
        'ms': f'<b>Oleh Vivien</b><span>Pereka dapur, CM Kitchen Design · Johor Bahru</span><span>Dikemas kini <time datetime="{TODAY}">{TODAY}</time></span>'}
    bylines = ''.join(f'<div class="lg" data-l="{l}"><p class="byline">{byline[l]}</p></div>' for l in LANGS)
    a = to_home(a.replace(first, backs + h1 + ledes + bylines).replace(' hidden>', '>', 1))
    titles = {l: strip_tags(t) for l, _, _, t, _ in heads}
    ledes_txt = {l: strip_tags(p) for l, _, _, _, p in heads}
    title = SEO[aid][lang] + ('｜' if lang == 'zh' else ' | ') + 'Vivien Kitchen Design'
    desc = desc_en if lang == 'en' else SEO[aid][lang + '_d']
    url = url_of(lang, fname)
    img = re.search(r'<img class="aimg" src="([^"]+)"', a).group(1)
    org = 'Vivien Kitchen Design'
    ld_article = {
        '@context': 'https://schema.org', '@type': 'Article',
        'headline': titles[lang][:110], 'description': desc, 'inLanguage': HREFLANG[lang],
        'image': f'{DOMAIN}/{img}', 'datePublished': PUBLISHED, 'dateModified': TODAY, 'mainEntityOfPage': url,
        'author': {'@type': 'Person', '@id': f'{DOMAIN}/#vivien', 'name': 'Vivien', 'jobTitle': 'Kitchen Designer',
                   'url': url_of(lang, 'index.html') + '#about',
                   'worksFor': {'@type': 'Organization', '@id': f'{DOMAIN}/#business', 'name': org, 'url': f'{DOMAIN}/'},
                   'knowsAbout': ['Honeycomb aluminium kitchen cabinets', 'Kitchen design', 'Kitchen layout planning'],
                   'sameAs': ['https://www.tiktok.com/@vivien.ng97', 'https://www.facebook.com/profile.php?id=61568703590714']},
        'publisher': {'@type': 'Organization', '@id': f'{DOMAIN}/#business', 'name': org,
                      'logo': {'@type': 'ImageObject', 'url': f'{DOMAIN}/images/logo-cm-kitchen-design.png'}},
        'about': {'@type': 'HomeAndConstructionBusiness', '@id': f'{DOMAIN}/#business', 'name': org, 'telephone': '+60187711702', 'sameAs': [GBP],
                  'address': {'@type': 'PostalAddress', 'streetAddress': '121, Jalan Sentral 24, Taman Nusa Sentral',
                              'addressLocality': 'Iskandar Puteri', 'addressRegion': 'Johor', 'postalCode': '79100', 'addressCountry': 'MY'}},
    }
    ld_crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': HOME_NAME[lang], 'item': url_of(lang, 'index.html')},
        {'@type': 'ListItem', 'position': 2, 'name': titles[lang], 'item': url}]}
    s = HEAD_ART.replace('{img}', f'{DOMAIN}/{img}') \
        .replace('{ld_article}', json.dumps(ld_article, ensure_ascii=False) + '</script>\n<script type="application/ld+json">'
                 + json.dumps({'@context': 'https://schema.org', **service_ld(aid, fname, lang, desc)}, ensure_ascii=False)) \
        .replace('{ld_crumb}', json.dumps(ld_crumb, ensure_ascii=False))
    related = ''.join(f'<div class="lg" data-l="{l}"><aside class="related" aria-label="{RELATED[l]}"><h2>{RELATED[l]}</h2><ul>' +
                      ''.join(f'<li><a href="{f}">{html.escape(art_title(k, l), False)}</a></li>' for k, f, _, _ in ARTICLES if k != aid) +
                      '</ul></aside></div>' for l in LANGS)
    s += to_home(header) + '\n<main id="top">\n' + a + '\n' + related + '\n</main>\n' + to_home(footer)
    s += '\n<a class="fab" id="fab" href="index.html#appointment">预约咨询</a>\n'
    s += '<script src="assets/site.js"></script>\n</body>\n</html>\n'
    return localize(s, lang, fname, title, desc)


# ---------------- customer project pages ----------------
def project_page(pr, lang):
    c, sid = pr[lang], pr['id']
    esc = lambda x: html.escape(x, quote=False)
    q = lambda x: html.escape(x, quote=True)

    def img(name, alt, lazy=True, cls=''):
        w, h = pr['img'][name]
        return (f'<img{cls} src="images/project-{sid}-{name}.jpg" alt="{q(alt)}" width="{w}" height="{h}"'
                + (' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"') + '>')

    def fig(name, cap):
        return f'<figure>{img(name, cap)}<figcaption>{esc(cap)}</figcaption></figure>'
    ul = lambda items: '<ul>' + ''.join(f'<li>{esc(i)}</li>' for i in items) + '</ul>'
    gal = lambda figs: '<div class="pgal two">' + ''.join(fig(n, t) for n, t in figs) + '</div>' if figs else ''
    paras = lambda xs: ''.join(f'<p>{esc(x)}</p>' for x in ([xs] if isinstance(xs, str) else xs))
    has = lambda k: bool(c.get(k))
    wa = 'https://wa.me/60187711702?text=' + quote(c['wa'])
    v = pr['video']
    wide = v['w'] > v['h']   # a vertical video sits next to the photo with the homeowner, so the page stays short
    video = (f'<figure class="pvid{" wide" if wide else ""}"><video controls playsinline preload="none" '
             f'poster="images/project-{sid}-{v["file"]}-poster.jpg" width="{v["w"]}" height="{v["h"]}">'
             f'<source src="images/project-{sid}-{v["file"]}.mp4" type="video/mp4"></video><figcaption>{esc(c["video_cap"])}</figcaption></figure>')
    # optional parts: a project shows only the sections it has text for
    concept_figs = c.get('concept_figs') or [('side-a', c['side_a']), ('side-b', c['side_b'])]
    ba_figs = c.get('ba_figs') or [('before-1', c['before']), ('after', c['after'])]
    body = (
        f'<a class="back" href="index.html#testimonials">{esc(c["back"])}</a>'
        f'<h1 class="at">{esc(c["h1"])}</h1><p class="lede">{esc(c["lede"])}</p>'
        '<dl class="pfacts">' + ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(x)}</dd></div>' for k, x in c['facts']) + '</dl>'
        + img('hero', c['hero_alt'], lazy=False, cls=' class="aimg"') +
        f'<h2>{esc(c["brief_h"])}</h2>' + paras(c['brief']) +
        f'<h2>{esc(c["concept_h"])}</h2>' + paras(c['concept']) + ul(c['concept_list']) + paras(c.get('concept_end', [])) +
        gal(concept_figs) +
        f'<h2>{esc(c["storage_h"])}</h2>' + ul(c['storage']) + gal(c['gallery']) +
        f'<h2>{esc(c["ba_h"])}</h2>' + gal(ba_figs) +
        (f'<h2>{esc(c["plan_h"])}</h2>' + paras(c['plan']) + (ul(c['plan_list']) if has('plan_list') else '') + gal(c.get('plan_figs'))
         if has('plan_h') else '') +
        f'<h2>{esc(c["video_h"])}</h2>' + (video + '<div class="pgal one">' + fig('handover', c['handover']) + '</div>' if wide
                                            else '<div class="pduo">' + video + fig('handover', c['handover']) + '</div>') +
        (f'<h2>{esc(c["tips_h"])}</h2>' + ul(c['tips']) +
         f'<p>{esc(c["tips_end"]).replace("{guide}", f"""<a href="{FILE['bespoke']}">{esc(c['guide'])}</a>""")}</p>' if has('tips_h') else '') +
        f'<div class="pcta"><h2>{esc(c["cta_h"])}</h2><p>{esc(c["cta"])}</p>'
        f'<a class="btn main" href="{wa}" target="_blank" rel="noopener">{esc(c["cta_btn"])}</a></div>'
        f'<aside class="related" aria-label="{q(c["related_h"])}"><h2>{esc(c["related_h"])}</h2><ul>'
        + ''.join(f'<li><a href="{FILE[k]}">{esc(art_title(k, lang))}</a></li>' for k in pr['related']) + '</ul></aside>'
    )
    title = c['seo'] + ('｜' if lang == 'zh' else ' | ') + 'Vivien Kitchen Design'
    url = url_of(lang, pr['file'])
    biz = {'@type': 'HomeAndConstructionBusiness', '@id': f'{DOMAIN}/#business', 'name': 'Vivien Kitchen Design'}
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': c['h1'][:110], 'description': c['desc'],
          'inLanguage': HREFLANG[lang], 'mainEntityOfPage': url, 'datePublished': PROJECTS_PUBLISHED, 'dateModified': TODAY,
          'image': [f'{DOMAIN}/images/project-{sid}-{n}.jpg' for n in list(pr['img'])[:4] if n != 'tour-poster'],
          'author': {'@type': 'Person', '@id': f'{DOMAIN}/#vivien', 'name': 'Vivien'}, 'publisher': biz, 'about': biz,
          'contentLocation': {'@type': 'Place', 'name': pr['place']}}
    ld_video = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': c['video_name'], 'description': c['video_cap'],
                'uploadDate': PROJECTS_PUBLISHED + 'T12:00:00+08:00', 'url': url, 'inLanguage': HREFLANG[lang], 'duration': f'PT{v["seconds"]}S',
                'thumbnailUrl': f'{DOMAIN}/images/project-{sid}-{v["file"]}-poster.jpg',
                'contentUrl': f'{DOMAIN}/images/project-{sid}-{v["file"]}.mp4', 'publisher': biz}
    ld_crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': HOME_NAME[lang], 'item': url_of(lang, 'index.html')},
        {'@type': 'ListItem', 'position': 2, 'name': c['h1'], 'item': url}]}
    s = HEAD_ART.replace('{img}', f'{DOMAIN}/images/project-{sid}-hero.jpg') \
        .replace('{ld_article}', json.dumps(ld, ensure_ascii=False) + '</script>\n<script type="application/ld+json">' + json.dumps(ld_video, ensure_ascii=False)) \
        .replace('{ld_crumb}', json.dumps(ld_crumb, ensure_ascii=False))
    s += to_home(header) + f'\n<main id="top">\n<article class="art proj"><div class="ar">{body}</div></article>\n</main>\n' + to_home(footer)
    s += '\n<a class="fab" id="fab" href="index.html#appointment">预约咨询</a>\n'
    s += '<script src="assets/site.js"></script>\n</body>\n</html>\n'
    return localize(s, lang, pr['file'], title, c['desc'])


# ---------------- single-file version (keeps the JavaScript language switch) ----------------
def inline_all(s):
    s = s.replace('<link rel="stylesheet" href="assets/site.css">', '<style>\n' + read('assets/site.css') + '</style>')
    s = s.replace('<script src="assets/i18n.js"></script>', '<script>\n' + read('assets/i18n.js') + '</script>')
    s = s.replace('<script src="assets/site.js"></script>', '<script>\n' + read('assets/site.js') + '</script>')
    cache = {}

    def data_uri(m):
        p = m.group(2)
        if p not in cache:
            cache[p] = f'data:{mimetypes.guess_type(p)[0]};base64,' + base64.b64encode(open(os.path.join(SRC, p), 'rb').read()).decode()
        return m.group(1) + cache[p]
    for f in PROJECT_FILES:   # project pages only exist on the website
        s = s.replace(f'href="{f}"', f'href="{DOMAIN}/{f}"')
    s = re.sub(r' srcset="[^"]*" sizes="[^"]*"', '', s)   # the single file carries one copy of each picture
    return re.sub(r'(src="|url\(|href="|data-bg=")(images/[\w.-]+)', data_uri, s)


# ---------------- pictures: WebP copies in several widths, so phones download small files ----------------
WEBP_CACHE = os.path.join(ROOT, '.webp-cache')   # converted once, reused by the next build
os.makedirs(WEBP_CACHE, exist_ok=True)
IMG_SIZES = [   # how wide each picture is shown (file name start, sizes attribute)
    ('logo-', '152px'), ('brands-', '160px'), ('hero-', '(max-width:760px) 150vw, 100vw'), ('project-teb2-handover', '(max-width:760px) 92vw, 420px'), ('designer-', '(max-width:860px) 92vw, 560px'),
    ('service-', '(max-width:640px) 92vw, 300px'), ('portfolio-', '(max-width:640px) 92vw, (max-width:1000px) 46vw, 380px'),
    ('video-', '(max-width:640px) 92vw, 380px'), ('testimonials-', '(max-width:640px) 92vw, 300px'),
    ('project-', '(max-width:760px) 46vw, 400px')]
WIDTHS = (320, 480, 640, 800, 1200, 1800)
made = {}


def webp(name):
    """[(width, file name)] of the WebP copies of images/<name>; only those smaller than the original are used."""
    if name in made:
        return made[name]
    src, stem = os.path.join(SRC, 'images', name), os.path.splitext(name)[0]
    size = os.path.getsize(src)
    out = []
    with Image.open(src) as im:
        full = im.width
        for w in [x for x in WIDTHS if x < full * 0.9] + [full]:
            fn = f'{stem}-{w}w.webp'
            cached = os.path.join(WEBP_CACHE, f'{int(os.path.getmtime(src))}-{size}-{fn}')
            if not os.path.exists(cached):
                pic = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
                if w != full:
                    pic = pic.resize((w, round(im.height * w / full)), Image.LANCZOS)
                pic.save(cached, 'WEBP', quality=80, method=6)
            if os.path.getsize(cached) < size:
                out.append((w, fn))
                shutil.copy(cached, os.path.join(OUT, 'images', fn))
    made[name] = out
    return out


ALT_MORE = {   # fuller picture descriptions; the short titles stay as the visible captions
    'portfolio-': {'en': '{}: custom cabinets by Vivien Kitchen Design', 'zh': '{}，Vivien Kitchen Design 定制橱柜', 'ms': '{}: kabinet tempahan oleh Vivien Kitchen Design'},
    'testimonials-': {'en': 'Vivien with the homeowner in the finished kitchen, {}, Johor', 'zh': 'Vivien 与屋主在完工的厨房合影：{}', 'ms': 'Vivien bersama pemilik rumah di dapur yang siap, {}, Johor'},
    'video-': {'en': 'Customer interview video: {}', 'zh': '顾客访谈视频：{}', 'ms': 'Video temu bual pelanggan: {}'},
    'service-': {'en': '{}, Vivien Kitchen Design', 'zh': '{}，Vivien Kitchen Design', 'ms': '{}, Vivien Kitchen Design'},
}


def pictures(s, lang):
    def one(m):
        tag, pre, name = m.group(0), m.group(1), m.group(2)
        for k, v in ALT_MORE.items():
            if name.startswith(k):
                tag = re.sub(r'alt="([^"]*)"', lambda a: 'alt="' + v[lang].format(a.group(1)) + '"', tag, count=1)
        files = webp(name)
        if not files:
            return tag
        tag = re.sub(r' (?:srcset|sizes)="[^"]*"', '', tag)
        sizes = next(v for k, v in IMG_SIZES if name.startswith(k))
        if 'class="aimg"' in tag:
            sizes = '(max-width:860px) 94vw, 820px'
        if 'loading="lazy"' in tag and 'decoding=' not in tag:
            tag = tag[:-1] + ' decoding="async">'
        return tag[:-1] + ' srcset="' + ', '.join(f'{pre}{f} {w}w' for w, f in files) + f'" sizes="{sizes}">'
    s = re.sub(r'<img\b[^>]*?src="((?:\.\./)?images/)([\w.-]+)"[^>]*>', one, s)

    def full(m):   # section backgrounds and video covers: one WebP copy
        files = webp(m.group(3))
        return m.group(1) + m.group(2) + (files[-1][1] if files else m.group(3)) + '"'
    return re.sub(r'((?:data-bg|poster)=")((?:\.\./)?images/)([\w.-]+)"', full, s)


# ---------------- write site ----------------
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
shutil.copytree(os.path.join(SRC, 'images'), os.path.join(OUT, 'images'))
os.makedirs(os.path.join(OUT, 'assets'))
for f in ('site.css', 'site.js'):
    shutil.copy(os.path.join(SRC, 'assets', f), os.path.join(OUT, 'assets', f))
pages = {}   # relative path -> html
for lang in LANGS:
    pages[DIR[lang] + 'index.html'] = home_page(lang)
    for aid, fname, seo, desc in ARTICLES:
        pages[DIR[lang] + fname] = article_page(aid, fname, seo, desc, lang)
    for pr in PROJECTS:
        pages[DIR[lang] + pr['file']] = project_page(pr, lang)
for rel, s in pages.items():
    write(os.path.join(OUT, rel), pictures(s, rel.split('/')[0] if '/' in rel else 'en'))
write(os.path.join(ROOT, 'vivien-kitchen.html'), inline_all(page))
for f in FILES:   # old English addresses (/en/...) now live at the root: send visitors and Google there
    new = url_of('en', f)
    write(os.path.join(OUT, 'en', f), f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved | Vivien Kitchen Design</title>'
          f'<link rel="canonical" href="{new}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={new}">'
          f'<script>location.replace("{new}"+location.hash)</script></head><body><p><a href="{new}">{new}</a></p></body></html>\n')
write(os.path.join(OUT, '404.html'), f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 | Vivien Kitchen Design</title>
<meta name="robots" content="noindex">
<link rel="icon" type="image/png" sizes="32x32" href="/images/favicon-32.png">
<link rel="stylesheet" href="/assets/site.css">
<style>.nf{{max-width:640px;margin:0 auto;padding:72px 16px;text-align:center}}.nf img{{width:152px;height:auto}}.nf h1{{font-size:28px;margin:24px 0 8px}}.nf p{{margin:6px 0;color:#6b5a48}}.nf .row{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-top:28px}}</style>
</head>
<body>
<main class="nf">
<a href="/"><img src="/images/logo-cm-kitchen-design.png" alt="Vivien Kitchen Design" width="304" height="160"></a>
<h1>Page not found</h1>
<p lang="zh-CN">找不到这个页面</p>
<p lang="ms">Halaman tidak dijumpai.</p>
<div class="row">
<a class="btn main" href="/">English home</a>
<a class="btn" href="/zh/" lang="zh-CN">中文首页</a>
<a class="btn" href="/ms/" lang="ms">Laman utama</a>
<a class="btn" href="https://wa.me/60187711702">WhatsApp 018 771 1702</a>
</div>
</main>
</body>
</html>
''')

def sitemap_media(l, f):
    """The page's own pictures, and the video on project pages, for Google Images and Google Video."""
    page_html = pages[DIR[l] + f]
    names = dict.fromkeys(re.findall(r'<img\b[^>]*?src="(?:\.\./)?images/((?!logo-|brands-)[\w.-]+)"', page_html))
    out = ''.join(f'<image:image><image:loc>{DOMAIN}/images/{n}</image:loc></image:image>' for n in names)
    for pr in PROJECTS:
        if pr['file'] == f:
            c, v = pr[l], pr['video']
            base = f'{DOMAIN}/images/project-{pr["id"]}-{v["file"]}'
            out += (f'<video:video><video:thumbnail_loc>{base}-poster.jpg</video:thumbnail_loc><video:title>{html.escape(c["video_name"])}</video:title>'
                    f'<video:description>{html.escape(c["video_cap"])}</video:description><video:content_loc>{base}.mp4</video:content_loc>'
                    f'<video:duration>{v["seconds"]}</video:duration><video:publication_date>{PROJECTS_PUBLISHED}</video:publication_date></video:video>')
    return out


write(os.path.join(OUT, 'sitemap.xml'),
      '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" '
      'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' +
      ''.join(f'  <url><loc>{url_of(l, f)}</loc><lastmod>{TODAY}</lastmod>' +
              ''.join(f'<xhtml:link rel="alternate" hreflang="{HREFLANG[x]}" href="{url_of(x, f)}"/>' for x in LANGS) +
              f'<xhtml:link rel="alternate" hreflang="x-default" href="{url_of(MAIN, f)}"/>{sitemap_media(l, f)}</url>\n'
              for f in SITE_FILES for l in LANGS) + '</urlset>\n')
bots = ['Googlebot', 'Bingbot', 'GPTBot', 'ClaudeBot', 'PerplexityBot', 'Google-Extended']
write(os.path.join(OUT, 'robots.txt'),
      ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in bots) + f'User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n')

en = lambda zh: T.get(html.unescape(zh), [zh])[0]
art_en_title = lambda aid: strip_tags(re.search(r'<h2 class="at">(.*?)</h2>', art_html[aid].split('data-l="en"')[1]).group(1))
llms = f'''# Vivien Kitchen Design

> Direct-factory honeycomb aluminium kitchen cabinet company in Johor Bahru, Malaysia (Vivien 铝橱设计). Bespoke design, fabrication and installation by our own team. Serves Johor Bahru first and Singapore second.

## Key facts
- Business: Vivien Kitchen Design (same name as the Google Business Profile); also known as Vivien 铝橱设计, Vivien Kitchen Design and CM Kitchen Design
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

## Languages
Every page exists in English ({DOMAIN}/, the main language), Chinese ({DOMAIN}/zh/) and Bahasa Malaysia ({DOMAIN}/ms/), with the same file names.

## Pages (English)
- [Home]({url_of("en", "index.html")}): services, portfolio, customer reviews, FAQ, booking
''' + ''.join(f'- [{art_en_title(a[0])}]({url_of("en", a[1])})\n' for a in ARTICLES) + '''
## Customer projects
''' + ''.join(f'- [{p["en"]["h1"]}]({url_of("en", p["file"])})\n' for p in PROJECTS) + f'''
## Frequently asked questions
''' + ''.join(f'- {en(q)}\n' for q, _ in faq) + f'''
## Social
- Facebook: https://www.facebook.com/profile.php?id=61568703590714
- Instagram: https://www.instagram.com/vivien_cmkitchendesign
- TikTok: https://www.tiktok.com/@vivien.ng97 and https://www.tiktok.com/@vivien_kabinet_dapur
- Xiaohongshu: https://xhslink.com/m/8Ccw0tJqpbk
- Google Business Profile: {GBP}
'''
write(os.path.join(OUT, 'llms.txt'), llms)
INDEXNOW_KEY = '179805072e1de68842c15fc2374f44e4'   # lets Bing / IndexNow know the site owner asked for a re-crawl
write(os.path.join(OUT, INDEXNOW_KEY + '.txt'), INDEXNOW_KEY)
shutil.copy(os.path.join(SRC, 'SEO-AEO-GEO-checklist.md'), os.path.join(OUT, 'SEO-AEO-GEO-checklist.md'))

# ---------------- checks ----------------
problems = []
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class I18nCheck(HTMLParser):
    """Single-file source: every Chinese text node outside a zh block must be a dictionary key (site.js translates it)."""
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


I18nCheck('vivien-kitchen.html(source)').feed(page)
for rel, s in pages.items():
    lang = rel.split('/')[0] if '/' in rel else MAIN
    body = s[s.index('<body>'):]
    nojs = re.sub(r'<script\b.*?</script>', '', body, flags=re.S)
    if lang != 'zh':
        for t in re.findall(r'>([^<>]+)<', nojs):
            if CJK.search(t) and t.strip() != '中文':
                problems.append(f'{rel}: Chinese text left: "{t.strip()[:50]}"')
        for at in re.findall(r'(?:alt|aria-label)="([^"]*)"', nojs):
            if CJK.search(at):
                problems.append(f'{rel}: Chinese attribute left: "{at[:50]}"')
        head = s[:s.index('<body>')]
        for m in re.findall(r'<title>(.*?)</title>|name="description" content="([^"]*)"', head):
            if CJK.search(''.join(m)):
                problems.append(f'{rel}: Chinese in title/description')
    if re.search(r'data-l="(?!%s")' % lang, s):
        problems.append(f'{rel}: other-language block left in page')
    if f'<html lang="{HTML_LANG[lang]}">' not in s:
        problems.append(f'{rel}: wrong <html lang>')
    if s.count('hreflang=') < 4 + 3:
        problems.append(f'{rel}: hreflang links missing')
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            j = json.loads(m.group(1))
            if lang != 'zh' and j.get('@type') in ('FAQPage', 'Article', 'BreadcrumbList') and CJK.search(json.dumps(j, ensure_ascii=False)):
                problems.append(f'{rel}: Chinese inside {j["@type"]} JSON-LD')
        except ValueError as e:
            problems.append(f'{rel}: JSON-LD does not parse: {e}')
    for b in BANNED:
        if re.search(b, nojs):
            problems.append(f'{rel}: banned word {b}')
    if not rel.endswith('index.html') and re.search(r'Silestone|Dekton', re.search(r'<main.*?</main>', s, re.S).group(0)):
        problems.append(f'{rel}: Silestone/Dekton inside article')
    if s.count('<h1') != 1:
        problems.append(f'{rel}: has {s.count("<h1")} <h1> elements')
    base = posixpath.dirname(rel)
    for ref in re.findall(r'(?:href|src)="([^"#:]+)(?:#[\w-]*)?"|url\(([^)]+)\)', nojs):
        ref = ref[0] or ref[1]
        if not ref or ref.startswith('//'):
            continue
        target = posixpath.normpath(posixpath.join(base, ref))
        if not os.path.exists(os.path.join(OUT, target)):
            problems.append(f'{rel}: broken link/file {ref}')
    if rel.endswith('index.html'):
        for m in re.finditer(r'href="#(\w+)"', s):
            if f'id="{m.group(1)}"' not in s:
                problems.append(f'{rel}: anchor #{m.group(1)} has no target')

ld_faq = next(j for j in (json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S))
              if j.get('@type') == 'FAQPage')
if [(q['name'], q['acceptedAnswer']['text']) for q in ld_faq['mainEntity']] != [(html.unescape(q), html.unescape(a)) for q, a in faq]:
    problems.append('FAQ JSON-LD in src/page.html differs from the visible Chinese FAQ')
for q, a in faq:
    for x in (q, a):
        if html.unescape(x) not in T:
            problems.append(f'FAQ text has no translation: {x[:40]}')
if T_DUPS:
    problems.append(f'duplicate dictionary keys: {sorted(T_DUPS)}')

# ---------------- zip ----------------
zp = os.path.join(ROOT, 'vivien-site.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for dp, _, fs in os.walk(OUT):
        for f in fs:
            full = os.path.join(dp, f)
            z.write(full, os.path.relpath(full, ROOT))

print(f'Built {len(pages)} pages ({len(FILES)} x {len(LANGS)} languages), {len(faq)} FAQs, '
      f'single file {os.path.getsize(os.path.join(ROOT, "vivien-kitchen.html")) // 1024} KB, zip {os.path.getsize(zp) // 1024} KB')
if problems:
    print('PROBLEMS:')
    for p in problems:
        print(' -', p)
    sys.exit(1)
print('All checks passed.')
