# EarlyLoot

Fan-made English guides & news site for **Call of Duty: Modern Warfare 4**, **ARC Raiders** and **GTA VI**.
Target domain: **earlyloot.com** (not registered yet). Static HTML, built by a small Python script, so it can be hosted anywhere (Vercel, Railway, Netlify, Cloudflare Pages).

## Quick start

```bash
pip install -r requirements.txt        # markdown, PyYAML, Pillow
python3 scripts/build.py               # -> dist/
python3 -m http.server -d dist 8000    # preview at http://localhost:8000
python3 scripts/shoot.py               # optional: screenshots into preview/ (needs playwright + Chrome)
```

Build flags: `--no-thumbs` reuses existing thumbnails and only renders missing ones. `--drafts` also builds drafts and future-dated articles.

## Folder layout

| Path | What it is |
|---|---|
| `site.yml` | Site name, URL and game hubs. The homepage hero and "Latest" sections are generated from the newest articles |
| `content/articles/*.md` | Articles (Markdown + YAML front matter) |
| `content/pages/*.md` | Static pages (About, Contact, Privacy Policy, Terms, Disclaimer) |
| `media/screenshots/<game>/` | Background images for thumbnails: `mw4/`, `arc-raiders/`, `gta6/` |
| `media/thumbs/` | Generated thumbnails (cache, also used as Open Graph images) |
| `static/` | CSS and fonts |
| `scripts/build.py` | Builder: pages, thumbnails, sitemap.xml, rss.xml (latest 30), robots.txt, favicons, 404 |
| `scripts/thumbs.py` | YouTube-style thumbnail renderer (Pillow) |
| `scripts/new_article.py` | Creates a new article skeleton |
| `dist/` | Build output. This is what you deploy. Don't edit by hand. |

## Adding an article (manually or from an automation)

1. Create the file:
   ```bash
   python3 scripts/new_article.py arc-raiders guide "Pendola Pass Shelter Locations" "SHELTER" "MAP" "Guide" green
   ```
   or just drop a `.md` file into `content/articles/` with this front matter:
   ```yaml
   ---
   title: "Pendola Pass Shelter Locations"
   slug: pendola-pass-shelter-locations      # URL: /articles/<slug>/
   game: arc-raiders                         # mw4 | arc-raiders | gta6
   category: guide                           # guide | news
   date: 2026-10-09                          # future date = scheduled (not built until that day)
   updated: 2026-10-10                       # optional
   description: "140-160 chars for Google + social cards"
   thumb: {line1: "SHELTER", line2: "MAP", accent: green, badge: "Guide"}   # accent: yellow | green
   image: my-shot.jpg                        # optional: force a background from media/screenshots/<game>/
   featured: true                            # optional: prefer this article in the homepage hero
   draft: true                               # optional: skip until removed
   sources:
     - {name: "Official source title", url: "https://..."}
   ---
   Body in Markdown. Every `## Heading` becomes a table-of-contents entry. Link official sources inline.
   ```
2. Run `python3 scripts/build.py`. It renders the article page, the thumbnail, the hub/category/home listings, the sitemap and the OG tags.
3. Deploy `dist/` (or push to git if the host builds automatically, see below).

**Editorial rules:** use only facts from official sources (publisher blogs, support pages, press releases), link them inline and in `sources`, publish no leaks as fact, and use no official logos, cover art or wallpapers.

**Automation:** a scheduled job (cron, GitHub Action or agent) only has to write a `.md` file into `content/articles/`, run `build.py` and deploy. Future-dated articles publish themselves on the first build on or after their date, so a daily rebuild also keeps the homepage hero pointed at the next launch.

## Images / screenshots

- Drop your own gameplay screenshots (JPG/PNG/WebP, ideally 1920×1080) into `media/screenshots/<game>/`.
- Real screenshots automatically replace `placeholder-*.jpg`. With several screenshots, each article gets one picked from its slug, so cards vary. Use `image:` to choose a specific one.
- Thumbnails are 1280×720 with big uppercase text (white + yellow/green, black outline, slight tilt) and an optional badge.
- The current `placeholder-ai.jpg` files are AI-generated stand-ins. The ARC Raiders one in particular doesn't look like the game and should be replaced.

## Homepage, hubs and RSS

No manual homepage edits. `build.py` makes the hero from the newest article, the "Latest news" grid and the per-game sections (GTA VI, MW4, ARC Raiders) from content, newest first. Same-day order follows the row order of `content/published-log.csv`. `/rss.xml` has the latest 30 articles. Outdated articles can carry an `update_note:` (markdown) in the front matter; it shows as an "Update" callout and marks the card "Archived".

## SEO

Every page gets a `<title>`, meta description, canonical URL, Open Graph + Twitter card (the article thumbnail is the OG image) and JSON-LD `Article`/`NewsArticle` on articles. The build also writes `sitemap.xml`, `robots.txt`, favicons (`favicon.ico`, `apple-touch-icon.png`, 192/512 icons) and `404.html`. If the domain changes, update `url:` in `site.yml`.

## Deploying (Cloudflare Workers)

- Source: GitHub repo `SDK432/earlyloot` (branch `main`). Every push auto-builds (`python3 scripts/build.py`) and deploys `dist/` as Workers static assets (`wrangler.jsonc`), in about 4–8 minutes.
- Publishing a new article = commit the `.md` (and its thumbnail inputs) to `main`. See `RUNBOOK-news.md`.
- `railway.toml` and `scripts/serve.py` are legacy (Railway is no longer used).
- `vercel.json` is kept only as an alternative and isn't used.
