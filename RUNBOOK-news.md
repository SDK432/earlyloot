# EarlyLoot news runbook (3 posts/day, auto-publish)

Repo: `/workspace/earlyloot` (`/workspace/gaming-site` is only a symlink to it; always use the real path) → GitHub `SDK432/earlyloot` (branch `main`) → **Cloudflare Workers** (static assets from `dist/`, `wrangler.jsonc`).
Every push to `main` auto-deploys in about 4–8 minutes. Live: https://earlyloot.com. **Never touch the Boost F1 project.**
**Web only: no Facebook** (Rick's rule since Nov 19; don't log in to or post on Facebook). Railway is no longer used.
Times: America/Guayaquil (UTC-5).

## 0. Before you start
```bash
cd /workspace/earlyloot && git pull --ff-only   # (pull is public, no token needed)
python3 scripts/published.py today                # how many already went out today (target: 3)
```
**STRICT SLOT SCHEDULE (UTC-5):** 3 topics/day at **12:00 PM** (photo), **3:00 PM** (photo), and **6:00 PM** (Reel). Never publish more than 1 article before 14:30, never more than 2 before 17:30, and never publish the Reel before 17:30. If a slot was missed, recover it at **9:00 PM** so every day finishes with 3 topics without bunching them together.
Prioritize **GTA VI** and **MW4/Warzone** across the 3 daily slots (12 PM, 3 PM, 6 PM), rotating between those two. Use **ARC Raiders** ONLY as a fallback when there is no fresh verifiable news for either GTA VI or MW4/Warzone. Freshness beats rotation.

## 1. Find news (last 24–48 h)
- Official sources first:
  - Rockstar Newswire (rockstargames.com/newswire) and rockstargames.com/VI
  - callofduty.com/blog
  - PlayStation Blog and Xbox Wire
  - arcraiders.com/news (including patch notes)
  - Official X accounts, as quoted by outlets
- Then reputable outlets for confirmation and context: IGN, Kotaku, Push Square, Eurogamer, PC Gamer, VGC, NME, Dexerto (only when they cite official sources).
- Example WebSearch queries, always with the current date: "GTA 6 news October 9 2026", "Modern Warfare 4 Warzone update today", "ARC Raiders patch notes October 2026".
- **Duplicate check, which is mandatory:** `python3 scripts/published.py check <2-3 keywords>`. Exit code 1 means it matches an earlier post.
  - Only write about the same topic again if there is a genuinely new development. Then use a new angle and slug, and link to the earlier article.
  - Also run `ls content/articles` and `rg -il "<keyword>" content/articles`.
- Pick the single biggest, verifiable story. Skip leaks, rumours and datamines (or clearly label them as unconfirmed; never present them as fact).

## 2. Write (Original, High-Value Content — AdSense Quality Standard)
```bash
python3 scripts/new_article.py <mw4|arc-raiders|gta6> <news|guide> "SEO Title"   # creates a draft skeleton
```
- **Target length & depth (never thin content):**
  - **News (`category: news`):** **600–900 words** (never < 500 words). Do not just summarize a press release: add a **"Meta / Player Impact"** section comparing it to previous patches or releases and explaining what players should do next.
  - **Guides & Meta Loadouts (`category: guide`):** **900–1,400 words**. Prioritize **MW4 / Warzone Meta Weapons & Loadouts** (modeled on top monetized sites like CharlieINTEL, Dexerto, and CODMunity) and deep GTA VI / ARC Raiders guides. Aim for at least **1 deep guide or meta loadout every 1–2 days** alongside daily news.
- **Required structure for Warzone / MW4 Meta Loadout guides (`category: guide`):**
  1. **SEO Title:** `Best [Weapon] Warzone Loadout: Attachments, Perks & Class Setup` (or top meta tier list).
  2. **Meta Context:** Why the weapon dominates right now (recent buffs/nerfs, pick rate, TTK/role).
  3. **Attachment Table:** Markdown table (`Slot | Attachment | Role`) covering all 5+ meta attachments.
  4. **Full Class Setup:** Secondary pairing, Perks, Lethal, Tactical, and Field Upgrade.
  5. **How to Unlock & Playstyle Tips:** Recoil control, ideal engagement range, and positioning.
  6. **Alternatives & FAQ:** 1–2 backup weapons + 3–4 short FAQ questions players search for.
- Fill in the front matter:
  - `title` is the longer SEO title, punchy and accurate. Example: "GTA 6 Radio Stations Revealed: Flash FM Returns, …".
  - Also set `slug`, `game`, `category: news` (or `guide`), `date: YYYY-MM-DD` (today; future dates are hidden until that day), `description` (max ~155 characters), `sources` (first source = the primary official URL) and `thumb` (see 3).
  - **Remove `draft: true`** so the post publishes.
- Body:
  - A lead paragraph with the key fact, the date and an inline link to the official source.
  - `##` sections (they become the table of contents).
  - Bullets for lists, and a "What's next" section with dates.
  - Inline links on every fact. Put third-party claims under the outlet's name ("Pitchfork reports…").
  - Link internally to related EarlyLoot articles (`/articles/<slug>/`).
- Don't copy sentences from sources. Quote briefly, with quotation marks and attribution.
- No official logos, cover art, key art or wallpapers anywhere.

## 3. Thumbnail — OFFICIAL NEW RULE (Dec 6, 2026): Google Flow 16:9 Illustrated Style (`style: flow`, 0 credits)
**NEVER use old Pillow cutouts (`thumbs_v2.py` / `thumbs.py`) for new articles.** Every new EarlyLoot article uses **ONE unified 16:9 cel-shaded comic-book key-art poster generated in Google Flow (`max_credits: 0`)** for BOTH `earlyloot.com` (`media/thumbs/<slug>.jpg`) AND Facebook (`RUNBOOK-facebook.md`):
- Front matter:
  ```yaml
  thumb: {style: flow}
  ```
- Generate the 16:9 poster **100% from scratch** in Google Flow (`flow_generate`, `type: "image"`, `max_credits: 0`, **NO `reference_images`** so Flow never clones old poses) following `RUNBOOK-facebook.md`, with a unique camera angle and scene specific to that story.
- Visually inspect the downloaded image (`read_file`) to confirm 100% spelling, correct topic, and zero official logos.
- Save the verified 16:9 image directly to `media/thumbs/<slug>.jpg` (so `scripts/build.py` preserves it untouched on Cloudflare Workers thanks to `style: flow`).
- Reuse that exact same verified image for the Facebook post via `scripts/fb_publish.py photo`.

### Legacy v2 Thumbnail Notes (archived — do not use for new posts)
Front matter:
```yaml
thumb: {style: v2, label: "GTA VI", lines: ["RADIO", "REVEALED"], key: 0, theme: neon, bg: media/characters/gta6-<scene>.jpg, bg_mode: full, side: left, badge: "NEW"}
```
- `label`: the game name as **plain bold text** (WARZONE, MW4, ARC RAIDERS, GTA VI). Never use the official logo or its lettering.
- `lines`: 2–4 words in total. `key` is the index of the huge yellow word; the other lines are white.
- `theme`:
  - `fire` (red/orange): good for CoD/Warzone.
  - `volt` (yellow).
  - `neon` (pink/orange): good for GTA/Vice City.
  - `ice` (blue): good for ARC Frozen Trail and winter.
- `character`: a transparent PNG in `media/characters/`. For ARC Raiders, use Rick's cutouts (see below). `side` is left or right; the text goes on the opposite side.
  - Available: `mw4-rick-01..08.png` (Rick's MW4/Warzone operators, **the only ones allowed for MW4/Warzone**, see below), `arc-raider.png`, `gta6-convertible.png` (low resolution, avoid large use).
  - New characters must be ORIGINAL look-alikes (e.g. a hooded operator with a generic skull-print balaclava, an extraction raider, a weapon close-up). Never Ghost or any official character, and no logos.
  - Generate on a plain background (GenerateImage, done by the parent agent), then cut out:
    ```bash
    python3 -c "from rembg import remove,new_session;from PIL import Image;s=new_session('isnet-general-use');remove(Image.open('in.png'),session=s).save('media/characters/NAME.png')"
    ```
  - **NEVER use drawn/vector props (`scripts/draw_props.py`, `prop-*.png` such as the helicopter or boombox) for ANY game.** Rick rejected them; `thumbs_v2.py` now refuses them.
- **GTA VI thumbnails MUST ALWAYS be a freshly generated, photoreal, cinematic full-bleed scene** (GenerateImage, done by the parent agent), in the style of Rick's GTA references: warm orange/pink sunset or neon city, police helicopters with searchlights over a skyline, muscle cars, highways at golden hour, beaches, Vice City vibe. No logos, no real people, no official characters, never the reference images themselves (they may be official art).
  - Use it as `bg: media/characters/gta6-<scene>.jpg`, `bg_mode: full`, no `character:`, `side: left` (text side). New scene every post; never reuse an earlier GTA image (check `rg -n "^thumb" content/articles/gta-*.md`).
  - GenerateImage returns a path outside the repo: copy the EXACT returned `/cursor/stores/...` path into `media/characters/gta6-<scene>.jpg` IMMEDIATELY (see "Saving GenerateImage output" above).
  - Before building, confirm the generated file exists on disk (`ls -la media/characters/gta6-<scene>.jpg`) and look at it: it must be photoreal with no drawn/cartoon elements. If the image can't be saved, retry generating; NEVER fall back to props or placeholders.
- **Cover source order for MW4/Warzone and GTA VI (follow exactly):**
  1. **Try GenerateImage ONCE** for a fresh photoreal scene, then `cp` the EXACT returned path into `media/characters/<name>.jpg` (see "Saving GenerateImage output"). If the file is on disk, use it.
  2. **If that fails, use the cover bank** (`content/cover-bank.json`, images in `media/characters/bank/`): `python3 scripts/cover_bank.py next mw4` (or `gta6`) prints an UNUSED image and its subject side. Use it as `bg: <file>, bg_mode: full`, no `character:`, `side: <side from the json>` (text lands opposite). Then mark it: `python3 scripts/cover_bank.py use <file> <slug>` and commit the json with the post. **Never reuse a bank image** (the script refuses).
  3. After using the bank, run `python3 scripts/cover_bank.py status`. **If fewer than 2 unused remain for that game, say so in the final report** so the parent can generate more.
  4. **Last resort only:** Rick's screenshots/cut-outs (MW4: `scripts/mw4_images.py`). Never drawn props.
- **Saving GenerateImage output (all games): this is why images "never reached disk" before.** GenerateImage returns a path like `/cursor/stores/<store>/.../attachments/<hash>.jpg`, and Shell CAN read it there (do NOT look under `/home/box/agent-data/.../assets/`). Right after generating:
  ```bash
  cp "<EXACT returned path>" media/characters/<name>.jpg \
   || cp "$(ls /cursor/stores/*/**/<hash>.* /home/box/agent-data/**/<hash>.* 2>/dev/null | head -1)" media/characters/<name>.jpg \
   || find /cursor/stores /home/box/agent-data -name '<hash>.*' 2>/dev/null
  ls -la media/characters/<name>.jpg
  ```
  Only if both the exact path and the hash search fail, regenerate (never props).
- **Photoreal full-bleed covers (`bg_mode: full`, all games) keep the photo's natural brightness and colors:** no rays, glow, colour wash, speed lines, halftone or vignette; only a soft dark gradient on the text side (the side opposite `side:`) for readability. This is built into `thumbs_v2.py`; don't add effects back. **`side` = the side where the MAIN SUBJECT is (soldier, helicopter, car); the text ALWAYS goes on the OPPOSITE side** (`side: left` -> text on the right). Look at the generated image first and set `side` to where its subject sits; check the rendered thumb by eye that no text covers the subject.
- Optional `bg: media/screenshots/...jpg` adds a faint, colour-graded scene under the rays (default `bg_mode: faint`); `bg_mode: full` uses the real scene, colour-graded, as the background.
- **ARC Raiders thumbnails MUST use Rick's own gameplay images** (never the AI placeholder):
  - Clean HUD-free scenes (1600x900): `media/screenshots/arc-raiders/clean/arc-01.jpg` … `arc-06.jpg`. Use them as `bg:` with `bg_mode: full`.
    - 01: forest/rocks; 02: misty path with a downed ARC; 03: swamp boardwalk/tunnel; 04: industrial dome interior; 05: top-down metal floor; 06: rainy open field.
  - Raider cutouts: `media/characters/arc-raider-rick-01.png`, `-02.png`, `-06.png`. Use them as `character:` (they're cut at the waist and sit on the bottom edge automatically).
  - **Rotate:** don't reuse the previous ARC post's character or background. Check what's been used with `rg -n "^thumb" content/articles/arc-*.md`, pick a different character/bg pair, and don't put a cutout on its own source screenshot (e.g. avoid rick-02 on arc-02).
  - Example: `thumb: {style: v2, label: "ARC RAIDERS", lines: ["HOTFIX", "IS LIVE"], key: 0, theme: ice, character: arc-raider-rick-02.png, side: right, bg: media/screenshots/arc-raiders/clean/arc-05.jpg, bg_mode: full, badge: "NEW"}`
  - New screenshots from Rick: put the raw PNGs at `media/screenshots/arc-raiders/rick-arc-NN.png` (they're gitignored). Add their crop and inpaint rectangles to `scripts/clean_shots.py` and run it. Visually confirm that no HUD remains, especially the player name, the ID string bottom-right, the compass and the prompts. Cut out with rembg (see 3), keeping only the largest component and filling holes.
- **MW4/Warzone thumbnails (DEFAULT, Rick's rule since Oct 15 2026): a freshly generated, photoreal, cinematic full-bleed scene of ORIGINAL tactical operators** (helmets, goggles, balaclavas, NO visible faces, no Ghost/official characters, no logos) in action: squads in smoky streets, fire and debris, rooftops, jungles, etc. Different scene every post (check `rg -n "^thumb" content/articles/mw4-*.md content/articles/warzone-*.md`).
  - Generate with GenerateImage, then copy the EXACT returned `/cursor/stores/...` path into `media/characters/wz-<scene>.jpg` IMMEDIATELY (see "Saving GenerateImage output") and confirm with `ls -la` before building. Look at it: photoreal, no drawn props. If saving fails, retry generating.
  - Thumb: `bg: media/characters/wz-<scene>.jpg, bg_mode: full`, no `character:`, `side` chosen so the text sits over the emptier half. Same yellow/white outlined text; `label` is plain text WARZONE or MW4.
  - Example: `thumb: {style: v2, label: "WARZONE", lines: ["SEASON 1", "IS COMING"], key: 0, theme: fire, bg: media/characters/wz-squad-street.jpg, bg_mode: full, side: right, badge: "NEW"}`
- **Fallback only** (when a generated image is impossible): Rick's own screenshots/cut-outs, rules below.
- **MW4/Warzone thumbnails fallback: Rick's own screenshots/cut-outs.** Never the old AI operators (`mw4-skull-operator.png`, `mw4-operator.png`) or `media/screenshots/mw4/placeholder-ai.jpg`, and never old-style thumbs for MW4.
  - Operator cut-outs (`character:`): `media/characters/mw4-rick-01.png` … `-08.png`. 01–03: purple-haired operator (01 full body, 02 aiming, 03 upper body with rifle); 04–08: red-masked hooded ninja operator (04 aiming, 05 rifle across chest, 06 full body aiming, 07 side view, 08 close-up).
  - Clean HUD-free scenes (`bg:` with `bg_mode: full`), 1600x900, in `media/screenshots/mw4-warzone/clean/`: 11 shooting range, 12 parachute over the island, 13 rooftop pre-deploy, 14 rooftop with red smoke, 15 interior corridor, 16 helicopter over the island. 01–10 are lobby close-ups of the operators (good as a solo full background with no cut-out; don't put a cut-out on top of its own source shot).
  - **Rotate, and consecutive posts must never repeat an image.** Run `python3 scripts/mw4_images.py next`: it suggests the least-recently-used character + scene, never the previous post's, never a cut-out on its own source shot. After writing the post, record it with `python3 scripts/mw4_images.py use <slug> <character.png> <bg path>`. The log is `content/mw4-image-usage.json` (committed).
  - Example: `thumb: {style: v2, label: "WARZONE", lines: ["NEW", "MAP"], key: 1, theme: fire, character: mw4-rick-03.png, side: right, bg: media/screenshots/mw4-warzone/clean/mw4-14.jpg, bg_mode: full, badge: "NEW"}`
  - `label` is plain text only (WARZONE, MW4, MW4 DMZ). Never the official logo, lettering or the in-game MW4 banner.
  - New screenshots from Rick: put raw PNGs at `media/screenshots/mw4-warzone/rick-mw4-NN.png` (gitignored). Add a crop box and inpaint rects to `scripts/clean_mw4.py` and run it; for cut-outs add the shot to `CUTS` in `scripts/cutout_mw4.py`, then add the new files to `SOURCE` in `scripts/mw4_images.py`. Visually confirm that no UI remains: WARZONE logo, nav bar, MW4 "RESERVAR" banner, left panels, party list/speaker icon, minimap, compass, countdown, prompts, ammo widget, and **every gamertag**.
- Old-style thumbnails (`line1/line2/accent`) still work.
- Preview: `python3 scripts/build.py`, then view `media/thumbs/<slug>.jpg`. Check that the text is readable and nothing is cut off.

## Google Analytics (do not remove)
- GA4 property **EarlyLoot**, measurement ID `G-NTL0BRKWXM` (zero after `NTL`). The gtag.js snippet lives in `scripts/build.py` (`GA_ID` / `GA_TAG`, injected right after `<head>` in `layout()`), so every generated page gets it.
- The GA tag must stay in the templates. Any new page template or layout must include `{GA_TAG}` right after `<head>`. After a build, `rg -c "G-NTL0BRKWXM" dist/index.html` should be non-zero.

## 4. Build and check locally
```bash
python3 scripts/build.py          # must print "Built N articles…" without errors
python3 scripts/shoot.py          # optional screenshots into preview/
python3 scripts/published.py add content/articles/<slug>.md
```

## 5. Publish
```bash
cd /workspace/earlyloot
git add -A && git -c user.name="EarlyLoot" -c user.email="y2rick432@gmail.com" commit -m "News: <short title>"
git -c credential.helper= -c 'credential.helper=!f() { echo username=x-access-token; echo "password=$(cat /workspace/earlyloot-secrets/github_token)"; }; f' push origin main
```
- The GitHub token lives ONLY in the protected file `/workspace/earlyloot-secrets/github_token` (outside the repo; fine-grained, SDK432/earlyloot only, Contents read/write, expires 2027-11-30). Pushing reads it through the credential helper above.
- **Never** print, echo or log the token, or write it to git config, remotes or the repo. The remote must stay `https://github.com/SDK432/earlyloot.git`. Verify with `git remote -v` and `git config --list | rg -i 'extraheader|helper'` (expect no output for the config check).
- If the push fails because the token file is missing or rejected, stop and report it; don't try other credentials.

## 6. Verify the deploy
- Cloudflare Workers auto-deploys from `main` in about 4–8 minutes. Poll until live:
  `curl -s -o /dev/null -w '%{http_code}\n' https://earlyloot.com/articles/<slug>/` should return 200 (poll every ~60 s).
- If the page is still 404 after about 15 minutes, push an empty commit (`git commit --allow-empty -m "Redeploy"`, same push command) and poll again.
- Also check that the thumbnail `/media/thumbs/<slug>.jpg` returns 200. The homepage hero, the "Latest" grids, the game hubs, `/news/` and `/rss.xml` are generated by `build.py` from the articles (newest first; same-day order follows `content/published-log.csv`), so they update by themselves. No manual homepage edits.
- Future-dated posts (`date:` later than the build day) are hidden until a build happens on/after that date. There is no hourly rebuild on Cloudflare, so only set today's date.

## 7. Report
Report to Rick in Spanish: title, live URL, thumbnail, sources, and any issues (token, deploy delay, duplicates).
