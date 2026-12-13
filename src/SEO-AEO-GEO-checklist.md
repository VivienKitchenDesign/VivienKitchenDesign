# SEO / AEO / GEO checklist: Vivien Kitchen Design

Target: Johor Bahru first, Singapore second. Never Melaka or Kuala Lumpur.

## Done in the site
- [x] Title `Vivien 铝橱设计｜新山蜂巢铝橱柜 Aluminium Kitchen Cabinet JB`; meta description names Johor Bahru and Singapore
- [x] `geo.region` (MY-01) and `geo.placename` meta on every page
- [x] LocalBusiness / HomeAndConstructionBusiness JSON-LD: name, address, phone, areaServed = Johor + Singapore, sameAs social links
- [x] FAQPage JSON-LD mirrors the visible FAQ word for word (the build script checks this)
- [x] Each article: own title, meta description, canonical URL, Open Graph tags, Article + BreadcrumbList JSON-LD, one H1
- [x] Answer-first writing: each FAQ answer and article section opens with the direct answer
- [x] Same name, address and phone (NAP) in the footer of every page, the contact card and the JSON-LD
- [x] Internal links: service cards and About pills → articles; "more guides" links between articles
- [x] `sitemap.xml` lists the home page and all 7 articles
- [x] `robots.txt` allows Googlebot, Bingbot, GPTBot, ClaudeBot, PerplexityBot, Google-Extended
- [x] `llms.txt` summarises the business, key facts, pages and FAQ questions
- [x] Separate URL per language: English `/` (main), 中文 `/zh/`, Malay `/ms/`, text in the HTML (no JavaScript needed), each with its own title, description and canonical
- [x] hreflang links (zh, en, ms, x-default) on every page and in `sitemap.xml`
- [x] FAQPage JSON-LD in all three languages; Article JSON-LD per language with Vivien as author (Person)
- [x] Visible author line and updated date on every article
- [x] Google Business Profile linked in LocalBusiness `sameAs` and the map button
- [x] Images compressed, with `alt`, `width` and `height`; no hot-linked images
- [x] No AggregateRating / review markup (no verified rating numbers yet)

## Needs the owner
- [x] Domain set: https://movakd.com (`DOMAIN` in `tools/build.py`)
- [x] Hosted on GitHub Pages (publishes on every push to `main`); Exabytes DNS points movakd.com to GitHub
- [ ] Tick **Enforce HTTPS** in the repo's Settings → Pages once GitHub has issued the certificate
- [ ] Google Search Console: verify the domain, submit `sitemap.xml`
- [ ] Google Business Profile: same name, address and phone as the website; link to the website
- [ ] Real Google rating and review count (only then add a rating badge)
- [ ] Project photos for the articles (TV console, shoe cabinet, wardrobe, vanity, finished homes)
- [ ] More customer videos from other countries
- [ ] Confirm whether "over 20 years" means years in business or years of passion

## After launch, every few months
- [ ] Check Search Console for the queries people use; add FAQ entries or article sections for them
- [ ] Ask happy customers for Google reviews that mention the area (e.g. "Iskandar Puteri", "Singapore")
- [ ] Keep NAP identical everywhere (Facebook, Instagram, Google Business Profile, directories)
