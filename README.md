# Vivien Kitchen Design website

Static trilingual site (中文 / English / Bahasa Malaysia) for Vivien 铝橱设计 / CM Kitchen Design.

## Where things live
| Path | What it is |
|---|---|
| `src/page.html` | The whole page: home sections + all 7 articles (edit text here) |
| `src/assets/i18n.js` | Translation dictionary, one line per Chinese text: `"中文": ["English", "Malay"]` |
| `src/assets/site.css`, `src/assets/site.js` | Styles and behaviour |
| `src/images/` | Compressed photos |
| `tools/build.py` | Builds everything below and checks it. **Domain is set here (`DOMAIN = ...`)** |
| `tools/test_site.py` | Browser test (390px + 1280px, all 3 languages, links, form, lightbox) |
| `vivien-site/` | **Upload this folder** (generated): English at the root (main language), 中文 in `zh/`, Malay in `ms/`; `en/` only holds redirects from the old English addresses (8 pages each, same file names), sitemap, robots, llms.txt |
| `vivien-kitchen.html` | Single-file version, images embedded, language buttons switch in place, articles open by `#hash` (generated) |
| `vivien-site.zip` | Zip of `vivien-site/` (generated) |

Do not edit `vivien-site/` or `vivien-kitchen.html` directly: they are overwritten on every build.

## After any change
```powershell
py tools/build.py
py tools/test_site.py
```
Both must end with "passed".

## Publishing (https://movakd.com)
The site is hosted on GitHub Pages. Every push to `main` runs `.github/workflows/pages.yml`,
which publishes the `vivien-site/` folder. So: build, test, commit, push, and the live site updates
a minute later (see the repo's **Actions** tab).

## Rules to keep
- Chinese is the source. Any new or changed Chinese text needs its English and Malay entry in `i18n.js` in the same change.
- FAQ: change the visible answer and the FAQPage JSON-LD in the `<head>` together (the build fails if they differ).
- No Melaka / Kuala Lumpur. No Silestone / Dekton inside articles. No invented numbers, prices or ratings.
