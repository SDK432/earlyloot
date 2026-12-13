#!/usr/bin/env python3
"""EarlyLoot static site builder.
content/articles/*.md + content/pages/*.md + site.yml  ->  dist/
Also renders thumbnails (scripts/thumbs.py), sitemap.xml, rss.xml, robots.txt, ads.txt, favicons.
The homepage hero, "Latest" grids and per-game sections are generated from the newest articles (no manual edits).
Usage: python3 scripts/build.py [--no-thumbs] [--drafts]"""
import os, re, sys, json, shutil, datetime, html, glob, csv, email.utils
import yaml, markdown
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thumbs
import thumbs_v2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.environ.get('DIST_DIR') or os.path.join(ROOT, 'dist')
CFG = yaml.safe_load(open(os.path.join(ROOT, 'site.yml'), encoding='utf-8'))
URL = CFG['url'].rstrip('/')
NAME = CFG['name']
GAMES = CFG['games']
TODAY = datetime.date.today()
ARGS = sys.argv[1:]
e = html.escape
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
MONTHS_LONG = 'January February March April May June July August September October November December'.split()

def fmt(d, long=False):
    return f"{MONTHS_LONG[d.month-1]} {d.day}, {d.year}" if long else f"{MONTHS[d.month-1]} {d.day}"

def as_date(v):
    return v if isinstance(v, datetime.date) else datetime.date.fromisoformat(str(v))

def read_md(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', raw, re.S)
    if not m: raise SystemExit(f'Missing front matter: {path}')
    meta = yaml.safe_load(m.group(1)) or {}
    md = markdown.Markdown(extensions=['toc', 'tables', 'attr_list', 'sane_lists'],
                           extension_configs={'toc': {'toc_depth': '2'}})
    body = md.convert(m.group(2))
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    meta['html'] = body
    meta['toc'] = [(t['id'], t['name']) for t in md.toc_tokens]
    meta['words'] = len(re.sub('<[^>]+>', ' ', body).split())
    return meta

# ---------- load content ----------
articles = []
for f in sorted(glob.glob(os.path.join(ROOT, 'content/articles/*.md'))):
    a = read_md(f)
    for k in ('title', 'slug', 'game', 'category', 'date', 'description'):
        if k not in a: raise SystemExit(f'{f}: missing "{k}" in front matter')
    if a['game'] not in GAMES: raise SystemExit(f'{f}: unknown game {a["game"]}')
    a['date'] = as_date(a['date'])
    if a.get('draft') and '--drafts' not in ARGS: continue
    if a['date'] > TODAY and '--drafts' not in ARGS: continue  # scheduled for the future
    a['url'] = f"/articles/{a['slug']}/"
    a['img'] = f"/media/thumbs/{a['slug']}.jpg"
    a['mins'] = max(1, round(a['words'] / 220))
    # Optional front matter `update_note` (markdown): shown as a callout at the top of an outdated article/guide.
    a['update_html'] = re.sub(r'^<p>|</p>$', '', markdown.markdown(a['update_note']).strip()) if a.get('update_note') else ''
    articles.append(a)
# Same-day order: later row in content/published-log.csv = published later (the routine appends a row per post).
LOG_ORDER = {}
_log = os.path.join(ROOT, 'content/published-log.csv')
if os.path.exists(_log):
    with open(_log, newline='', encoding='utf-8') as _f:
        for _i, _r in enumerate(csv.DictReader(_f)): LOG_ORDER[_r['slug']] = _i
articles.sort(key=lambda a: (a['date'], LOG_ORDER.get(a['slug'], -1), a.get('featured', False), a['title']), reverse=True)
pages = [read_md(f) for f in sorted(glob.glob(os.path.join(ROOT, 'content/pages/*.md')))]

# ---------- output dir ----------
if os.path.exists(DIST): shutil.rmtree(DIST)
shutil.copytree(os.path.join(ROOT, 'static'), os.path.join(DIST, 'static'))
os.makedirs(os.path.join(DIST, 'media/thumbs'))

# ---------- thumbnails ----------
cache = os.path.join(ROOT, 'media/thumbs')
os.makedirs(cache, exist_ok=True)
for a in articles:
    t = a.get('thumb') or {}
    out = os.path.join(cache, a['slug'] + '.jpg')
    if t.get('style') == 'flow' and os.path.exists(out):
        pass  # Keep custom Google Flow 16:9 artwork as-is (do not overwrite with Pillow)
    elif '--no-thumbs' not in ARGS or not os.path.exists(out):
        words = a['title'].split()
        if t.get('style') == 'v2':
            thumbs_v2.render(out, t.get('lines') or [t.get('line1', ''), t.get('line2', '')], int(t.get('key', 0)),
                             t.get('label', GAMES.get(a['game'], {}).get('short', '')), t.get('theme', 'fire'),
                             t.get('character'), t.get('side', 'right'), t.get('badge'), t.get('bg'), t.get('bg_mode', 'faint'), float(t.get('shade', 1.0)))
        else:
            thumbs.render(out, a['game'], a['slug'], t.get('line1', ' '.join(words[:2])),
                        t.get('line2', ' '.join(words[2:4])), t.get('accent', 'yellow'),
                        t.get('badge'), a.get('image'))
    shutil.copy(out, os.path.join(DIST, 'media/thumbs'))

# In-article images (guides and similar)
articles_media = os.path.join(ROOT, 'media/articles')
if os.path.isdir(articles_media):
    shutil.copytree(articles_media, os.path.join(DIST, 'media/articles'))

# ---------- favicon ----------
def favicons():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 511, 511), 96, fill=(11, 13, 18))
    d.rounded_rectangle((28, 28, 483, 483), 76, fill=(124, 255, 58))
    f = ImageFont.truetype(thumbs.FONT, 380); b = d.textbbox((0, 0), 'E', font=f)
    d.text(((512 - (b[2] - b[0])) / 2 - b[0], (512 - (b[3] - b[1])) / 2 - b[1]), 'E', font=f, fill=(11, 13, 18))
    im.save(os.path.join(DIST, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)])
    im.resize((180, 180), Image.LANCZOS).save(os.path.join(DIST, 'apple-touch-icon.png'))
    im.resize((192, 192), Image.LANCZOS).save(os.path.join(DIST, 'icon-192.png'))
    im.save(os.path.join(DIST, 'icon-512.png'))
favicons()

# ---------- templates ----------
NAV = [('MW4', '/mw4/'), ('ARC Raiders', '/arc-raiders/'), ('GTA VI', '/gta6/'), ('Guides', '/guides/'), ('News', '/news/')]

# Google Analytics 4 (property "EarlyLoot") and AdSense Auto ads. Must stay in layout() so every page includes them.
GA_ID = 'G-NTL0BRKWXM'
GA_TAG = (f'<!-- Google tag (gtag.js) -->\n<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n'
          f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>\n")
ADSENSE_TAG = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9812386281111905" crossorigin="anonymous"></script>\n'

def logo(): return 'Early<b>Loot</b>'

def layout(path, title, desc, body, og_img=None, og_type='website', extra_head='', robots='index,follow,max-image-preview:large'):
    canon = URL + path
    img = URL + (og_img or '/media/og-default.jpg')
    navh = ''.join(f'<a href="{u}"{" class=on" if path.startswith(u) else ""}>{n}</a>' for n, u in NAV)
    full_title = title if title.startswith(NAME) else f'{title} | {NAME}'
    return f'''<!doctype html><html lang="en"><head>{GA_TAG}{ADSENSE_TAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="{robots}">
<title>{e(full_title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}"><meta name="theme-color" content="#0b0d12">
<meta property="og:site_name" content="{NAME}"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{img}">
<meta property="og:image:width" content="1280"><meta property="og:image:height" content="720">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/static/fonts/Anton-Regular.ttf" as="font" type="font/ttf" crossorigin>
<link rel="alternate" type="application/rss+xml" title="{NAME} RSS" href="/rss.xml">
<link rel="stylesheet" href="/static/style.css">{extra_head}
</head><body>
<header><div class="wrap"><a class="logo d" href="/">{logo()}</a><nav id="nav">{navh}</nav>
<a class="sub" href="/news/">Latest news</a><button class="menu" aria-label="Menu" onclick="document.body.classList.toggle('open')">☰</button></div></header>
{body}
<footer><div class="wrap fgrid"><div><a class="logo d" href="/">{logo()}</a><p>{e(CFG["tagline"])}.</p></div>
<div><h5>Games</h5><a href="/mw4/">Modern Warfare 4</a><a href="/arc-raiders/">ARC Raiders</a><a href="/gta6/">GTA VI</a></div>
<div><h5>Site</h5><a href="/guides/">Guides</a><a href="/news/">News</a><a href="/rss.xml">RSS</a><a href="https://www.facebook.com/1294021153804153" target="_blank" rel="noopener">Facebook</a><a href="/about/">About</a><a href="/contact/">Contact</a></div>
<div><h5>Legal</h5><a href="/privacy/">Privacy Policy</a><a href="/terms/">Terms of Use</a><a href="/disclaimer/">Disclaimer</a></div></div>
<div class="wrap legal">{NAME} is an independent, fan-made site. Not affiliated with, endorsed or sponsored by Activision, Embark Studios or Rockstar Games. All game names and trademarks belong to their respective owners. Images are our own screenshots or original artwork. © {TODAY.year} {NAME}.</div></footer>
</body></html>'''

def card(a, big=False):
    g = GAMES[a['game']]
    tagc = 'y' if a['category'] == 'guide' else ''
    label = f'{a["category"].title()} · Archived' if a['update_html'] else a['category'].title()
    return f'''<a class="card" href="{a["url"]}"><img src="{a["img"]}" alt="{e(a["title"])}" loading="lazy" width="1280" height="720">
<div><span class="tag {tagc}">{e(g["short"])} · {label}</span><h3>{e(a["title"])}</h3><p>{e(a["description"])}</p></div></a>'''

def more_box(gk, items):
    """Compact 'more headlines' box for a game: newest first, generated from content."""
    g = GAMES[gk]
    rows = ''.join(f'<li><b>{fmt(x["date"])}</b><a href="{x["url"]}">{e(x["title"])}</a></li>' for x in items)
    return f'<div class="card gbox"><div><span class="tag">More {e(g["short"])}</span><h3 class="d">{e(g["name"])}</h3><ul>{rows}</ul><a class="more" href="/{gk}/">All {e(g["short"])} coverage →</a></div></div>'

def write(path, content):
    p = os.path.join(DIST, path.strip('/'), 'index.html') if not path.endswith('.html') else os.path.join(DIST, path.strip('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(content)

# ---------- home ----------
# Hero = newest article (auto). "Latest news" = the next 6. Game sections = newest per game. No manual edits needed.
hero_a = articles[0]
g = GAMES[hero_a['game']]
hero = f'''<div class="hero"><a href="{hero_a["url"]}"><img src="{hero_a["img"]}" alt="{e(hero_a["title"])}" width="1280" height="720" fetchpriority="high"></a><div>
<span class="tag">Latest · {e(g["short"])} · {fmt(hero_a["date"], True)}</span><h1 class="d t">{e(hero_a["title"])}</h1>
<p>{e(hero_a["description"])}</p>
<a class="btn" href="{hero_a["url"]}">Read the story →</a></div></div>'''
latest = ''.join(card(a) for a in articles[1:7])
sections = ''
for gk in ('gta6', 'mw4', 'arc-raiders'):
    gv = GAMES[gk]
    ga = [a for a in articles if a['game'] == gk]
    sections += f'<section><h2 class="st d"><a href="/{gk}/">Latest {e(gv["short"])} news</a></h2><div class="grid">{"".join(card(a) for a in ga[:2])}{more_box(gk, ga[2:6])}</div></section>'
write('/', layout('/', f'{NAME}: News & Guides for GTA VI, MW4 / Warzone and ARC Raiders', CFG['description'],
      f'<main class="wrap">{hero}<section><h2 class="st d"><a href="/news/">Latest news</a></h2><div class="grid">{latest}</div></section>{sections}</main>',
      og_img=hero_a['img']))

# ---------- paginated hub helper ----------
PER_PAGE = 24

def render_paginated(base_path, items, title_fn, desc, header_html, og_img=None):
    total_pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    for page_num in range(1, total_pages + 1):
        chunk = items[(page_num - 1) * PER_PAGE : page_num * PER_PAGE]
        page_path = base_path if page_num == 1 else f'{base_path}page/{page_num}/'
        prev_path = None if page_num == 1 else (base_path if page_num == 2 else f'{base_path}page/{page_num - 1}/')
        next_path = f'{base_path}page/{page_num + 1}/' if page_num < total_pages else None
        extra_head = ''
        if prev_path: extra_head += f'<link rel="prev" href="{URL}{prev_path}">'
        if next_path: extra_head += f'<link rel="next" href="{URL}{next_path}">'
        pager = ''
        if total_pages > 1:
            parts = []
            if prev_path: parts.append(f'<a href="{prev_path}">← Newer</a>')
            parts.append(f'<span class="cur">Page {page_num} of {total_pages}</span>')
            if next_path: parts.append(f'<a href="{next_path}">Older →</a>')
            pager = f'<nav class="pager" aria-label="Pagination">{"".join(parts)}</nav>'
        cards = "".join(card(a) for a in chunk) or "<p>Coverage coming soon.</p>"
        body = f'<main class="wrap">{header_html}<div class="grid">{cards}</div>{pager}</main>'
        write(page_path, layout(page_path, title_fn(page_num), desc, body, og_img=og_img, extra_head=extra_head))

# ---------- game hubs ----------
for gk, gv in GAMES.items():
    items = [a for a in articles if a['game'] == gk]
    dates = (f'<div class="dates"><div class="date"><small>Articles</small><span class="d">{len(items)}</span></div>'
             f'<div class="date"><small>Latest</small><span class="d">{fmt(items[0]["date"])}</span></div></div>') if items else ''
    header_html = f'<div class="hub"><span class="tag">Game hub</span><h1 class="d">{e(gv["name"])}</h1><p>{e(gv["blurb"])}</p>{dates}</div>'
    render_paginated(
        f'/{gk}/', items,
        lambda n, name=gv["name"]: f'{name} Guides, News & Release Dates' + (f' (Page {n})' if n > 1 else ''),
        f'{gv["blurb"]} Guides and news from {NAME}.',
        header_html,
        og_img=items[0]['img'] if items else None,
    )

# ---------- category hubs ----------
for cat, title, blurb in [('guide', 'Guides', 'Practical guides, loadouts, and explainers for MW4, ARC Raiders and GTA VI.'),
                          ('news', 'News', 'The latest confirmed news for MW4, ARC Raiders and GTA VI, sourced from official announcements.')]:
    items = [a for a in articles if a['category'] == cat]
    path = f'/{title.lower()}/'
    header_html = f'<div class="hub"><h1 class="d">{title}</h1><p>{blurb}</p></div>'
    render_paginated(
        path, items,
        lambda n, t=title: f'{t}: MW4, ARC Raiders & GTA VI' + (f' (Page {n})' if n > 1 else ''),
        blurb,
        header_html,
        og_img=items[0]['img'] if items else None,
    )

# ---------- articles ----------
for a in articles:
    g = GAMES[a['game']]
    author_name = a.get('author') or 'Ricardo Aules'
    toc = ''.join(f'<li><a href="#{i}">{e(n)}</a></li>' for i, n in a['toc'])
    src = ''.join(f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["name"])}</a></li>' for s in a.get('sources', []))
    related = [x for x in articles if x is not a and x['game'] == a['game']] + [x for x in articles if x['game'] != a['game']]
    upd = f' · Updated {fmt(as_date(a["updated"]), True)}' if a.get('updated') else ''
    pub_iso = f'{a["date"]}T12:00:00-05:00'
    mod_iso = f'{as_date(a.get("updated", a["date"]))}T12:00:00-05:00'
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'NewsArticle' if a['category'] == 'news' else 'Article',
                     'headline': a['title'], 'description': a['description'], 'inLanguage': 'en',
                     'articleSection': g['name'],
                     'image': [{'@type': 'ImageObject', 'url': URL + a['img'], 'width': 1280, 'height': 720}],
                     'datePublished': pub_iso, 'dateModified': mod_iso,
                     'author': {'@type': 'Person', 'name': author_name, 'url': URL + '/about/'},
                     'publisher': {'@type': 'Organization', 'name': NAME, 'url': URL + '/', 'sameAs': ['https://www.facebook.com/1294021153804153'], 'logo': {'@type': 'ImageObject', 'url': URL + '/icon-512.png', 'width': 512, 'height': 512}},
                     'mainEntityOfPage': {'@type': 'WebPage', '@id': URL + a['url']}})
    author_box = (f'<div class="author-box"><strong>Written &amp; edited by {e(author_name)}</strong> · '
                  f'Every EarlyLoot story is verified against official announcements and patch notes. '
                  f'Read our <a href="/about/">editorial standards</a> or <a href="/contact/">send a correction</a>.</div>')
    body = f'''<main class="wrap art"><article><div class="crumbs"><a href="/">Home</a> › <a href="/{a["game"]}/">{e(g["name"])}</a> › <a href="/{"guides" if a["category"]=="guide" else "news"}/">{a["category"].title()}</a></div>
<span class="tag {"y" if a["category"]=="guide" else ""}">{e(g["short"])} · {a["category"].title()}</span><h1 class="d">{e(a["title"])}</h1>
<div class="meta">By <a href="/about/">{e(author_name)}</a> · <time datetime="{pub_iso}">{fmt(a["date"], True)}</time>{upd} · {a["mins"]} min read</div>
<img class="heroimg" src="{a["img"]}" alt="{e(a["title"])}" width="1280" height="720" fetchpriority="high">{f'<div class="update-note"><b>Update:</b> {a["update_html"]}</div>' if a['update_html'] else ''}<div class="body">{a["html"]}</div>
{f'<div class="sources"><h4>Sources</h4><ol>{src}</ol></div>' if src else ''}{author_box}</article>
<aside><div class="box"><h4>In this article</h4><ol>{toc}</ol></div></aside></main>
<section class="wrap"><h2 class="st d">Read next</h2><div class="grid">{"".join(card(x) for x in related[:3])}</div></section>'''
    write(a['url'], layout(a['url'], a['title'], a['description'], body, og_img=a['img'], og_type='article',
          extra_head=f'<meta property="article:published_time" content="{pub_iso}"><meta property="article:modified_time" content="{mod_iso}"><script type="application/ld+json">{ld}</script>'))

# ---------- static pages ----------
for p in pages:
    path = f'/{p["slug"]}/'
    write(path, layout(path, p['title'], p['description'], f'<main class="wrap page"><h1 class="d">{e(p["title"])}</h1><div class="body">{p["html"]}</div></main>'))

write('404.html', layout('/404', 'Page not found', 'This page does not exist.', robots='noindex,follow', body='<main class="wrap page"><h1 class="d">404: Wrong drop zone</h1><p>This page doesn\'t exist. <a class="btn" href="/">Back to home</a></p></main>'))

# default OG image = hero thumb
shutil.copy(os.path.join(DIST, hero_a['img'].lstrip('/')), os.path.join(DIST, 'media/og-default.jpg'))

# ---------- sitemap / robots ----------
NEWEST = articles[0]['date']
urls = [('/', NEWEST)] + [(f'/{k}/', max([a['date'] for a in articles if a['game'] == k] or [NEWEST])) for k in GAMES] + [('/guides/', NEWEST), ('/news/', NEWEST)] \
     + [(a['url'], as_date(a.get('updated', a['date']))) for a in articles] + [(f'/{p["slug"]}/', TODAY) for p in pages]
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
     ''.join(f'  <url><loc>{URL}{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls) + '</urlset>\n'
open(os.path.join(DIST, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)

# ---------- RSS 2.0 (latest 30) ----------
def rfc822(d): return email.utils.format_datetime(datetime.datetime(d.year, d.month, d.day, 12, 0, tzinfo=datetime.timezone.utc))
items = ''
for a in articles[:30]:
    size = os.path.getsize(os.path.join(DIST, a['img'].lstrip('/')))
    items += (f'<item><title>{e(a["title"])}</title><link>{URL}{a["url"]}</link><guid isPermaLink="true">{URL}{a["url"]}</guid>'
              f'<pubDate>{rfc822(a["date"])}</pubDate><category>{e(GAMES[a["game"]]["short"])}</category><description>{e(a["description"])}</description>'
              f'<enclosure url="{URL}{a["img"]}" length="{size}" type="image/jpeg"/><media:thumbnail url="{URL}{a["img"]}" width="1280" height="720"/></item>\n')
rss = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">\n<channel>\n'
       f'<title>{NAME}</title><link>{URL}/</link><description>{e(CFG["description"])}</description><language>en-us</language>\n'
       f'<lastBuildDate>{rfc822(NEWEST)}</lastBuildDate><atom:link href="{URL}/rss.xml" rel="self" type="application/rss+xml"/>\n'
       f'<image><url>{URL}/icon-512.png</url><title>{NAME}</title><link>{URL}/</link></image>\n{items}</channel>\n</rss>\n')
open(os.path.join(DIST, 'rss.xml'), 'w', encoding='utf-8').write(rss)
open(os.path.join(DIST, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: Mediapartners-Google\nAllow: /\n\nUser-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n')
shutil.copy(os.path.join(ROOT, 'ads.txt'), os.path.join(DIST, 'ads.txt'))
print(f'Built {len(articles)} articles, {len(pages)} pages, {len(urls)} sitemap URLs -> {DIST}')
