# EarlyLoot Facebook Post Runbook (16:9 Horizontal via Flow)

Official visual standard for **EarlyLoot** Facebook posts, aligned 100% with `earlyloot.com` branding and generated at **0 credits** in **Google Flow** (`Nano Banana 2.1`, `16:9` / `1920x1080` horizontal).

## 1. Fixed Brand System (Never Change)
- **Aspect ratio:** `16:9` horizontal (matches Flow's default `crop_16_9` composer — no manual ratio switching).
- **Art style:** High-contrast cel-shaded comic-book / video-game key-art illustration with crisp dark ink outlines, glowing rim light, and dramatic background atmosphere. **Never** use photo cutouts or screenshots; **never** include official game/publisher logos or official characters (always original stylized characters).
- **Top-left badge:** Dark `#0B0D12` rounded pill with neon-lime `#7CFF3A` border reading `EARLYLOOT` (`EARLY` in crisp white, `LOOT` in neon lime `#7CFF3A`).
- **Top-right tag:** Bright yellow `#FFD60A` rounded pill with bold black uppercase category tag:
  - `DATA` | `DID YOU KNOW?` | `NEWS` | `EASTER EGG` | `TRUE OR FALSE` | `GUIDE`
- **Right-side typography block:** Deep dark shadow transition behind slanted bold condensed uppercase lettering with heavy black outlines, separated by glowing diagonal neon slashes in the game's theme color, followed by a vertical neon accent bar beside a short crisp white supporting stat/fact.
- **Bottom CTA bar:** Full-width bright yellow `#FFD60A` rounded pill with bold black engagement question (`Comment YES or NO!`, `Comment below!`, `Agree or disagree?`).

## 2. Game Color Themes
| Game | Theme | Neon Accent | Typical Scene Elements |
|---|---|---|---|
| **GTA VI** | `neon` | Hot pink `#FF2EA4` → Purple `#A42EFF` | Stylish original character, sports car, Vice City skyline, palm trees, helicopter, pink-orange sunset |
| **MW4 / Warzone** | `fire` | Fiery orange `#FF8A18` → Crimson `#EB2018` | Original masked tactical operator (helmet, goggles, balaclava, no visible face), smoky burning skyline, embers, helicopter |
| **ARC Raiders** | `ice` | Electric cyan `#00E5FF` → Cobalt `#1876FF` | Original retro-futuristic scavenger raider (vintage visor helmet, backpack, rugged sci-fi rifle), misty industrial domes, mechanical drones |

## 3. Master Flow Prompt Template (`flow_generate`, `type: "image"`, `max_credits: 0`)
**NEVER attach `media/fb-style-ref-16x9.jpg` in `reference_images`** (attaching a fixed reference makes Flow clone the same standing pose across posts). Always generate **100% from scratch** (omit `reference_images` and omit `aspect_ratio` while keeping Flow's composer on `16:9` Landscape) with a **completely unique camera angle, setting, and action pose** tailored to that exact story — never repeat a standing front-facing character pose or reuse the previous post's composition:

```text
16:9 horizontal widescreen gaming news poster in dramatic high-contrast graphic-novel comic key-art illustration style with bold ink lines and cinematic lighting, adapted into a <THEME_COLORS> theme for <GAME>.
Completely original scene and camera angle (varied per post — e.g., low-angle indoor ambush, over-the-shoulder action, dramatic vehicle chase, cockpit/HUD view, rooftop vantage, close-up tactical prop): <UNIQUE_STORY_SPECIFIC_SCENE_AND_ACTION>.
Right side transitions smoothly into deep dark shadow behind bold slanted condensed uppercase display typography:
top title '<GAME_TITLE>' ('<WHITE_PART>' in crisp white, '<ACCENT_PART>' in <THEME_GRADIENT> with thick black outline),
directly below in white italic '<LINE_1>',
a sharp glowing <ACCENT_COLOR> diagonal slash underneath,
then in massive bright yellow italic with thick black outline '<YELLOW_HOOK_LINE>',
followed by a vertical <ACCENT_COLOR> accent bar beside clean white bold text: '<SHORT_FACT>'.
Top-left corner: compact dark rounded pill with bright neon-lime green border reading 'EARLYLOOT' ('EARLY' in white, 'LOOT' in neon lime green).
Top-right corner: bright yellow rounded pill reading '<TAG>' in bold black uppercase.
Bottom edge: full-width bright yellow rounded pill CTA reading in bold black text: '<ENGAGEMENT_CTA>'.
Exact spelling on every single word, clean publish-ready 16:9 horizontal widescreen poster with zero official game logos.
```

## 4. Daily Publishing Schedule & 1-to-1 Sync Rule (America/Guayaquil, UTC-5)
- **3 posts/day — STRICT FIXED SLOTS:** **12:00 PM** (16:9 static photo), **3:00 PM** (16:9 static photo), and **6:00 PM** (9:16 Narrated Reel).
- **STRICT SLOT CAP (NEVER BUNCH POSTS TOGETHER):**
  - **12:00 PM slot (`< 14:30`):** Max **1** post logged today. Always 16:9 static photo.
  - **3:00 PM slot (`14:30–17:29`):** Max **2** posts logged today. Always 16:9 static photo — **NEVER publish a Reel at 3:00 PM**, even if 0 Reels are logged yet! If 2 posts are already logged before 17:30, STOP immediately.
  - **6:00 PM slot (`17:30–20:29`):** Max **3** posts logged today. This 3rd post is the **daily 9:16 Narrated Reel**.
  - **9:00 PM recovery slot (`>= 20:30`):** ONLY if a scheduled slot was missed earlier and fewer than 3 posts are logged today, publish the missing post(s) (3 total/day).
- **STRICT 1-TO-1 SYNC RULE:** Every slot MUST publish the **EXACT SAME news story** and the **EXACT SAME 16:9 Google Flow artwork** on both `earlyloot.com` and Facebook — NEVER post a different game/story on Facebook than the one just published on the web!
- **STRICT LINK-IN-FIRST-COMMENT RULE (Updated Dec 6, 2026):** Wait until the `earlyloot.com` article URL returns HTTP `200` on Cloudflare. **NEVER place external URLs in the main post caption** (Facebook throttles reach on posts with links in the body). Instead, end the main caption (`preview/fb-caption.txt`) with `"Full story link in the first comment!"` and ALWAYS pass the full `https://earlyloot.com/articles/<slug>/` link in the **first comment** via `--comment-file preview/fb-comment.txt`.
- **Format mix:** 2 illustrated **16:9 horizontal posts** (12:00 PM & 3:00 PM, 0 credits in Flow) + **1 Narrated Reel per day** (9:16 vertical short video at **6:00 PM**).
- **STRICT ZERO-CREDIT NARRATED REEL RULE:** **NEVER spend Flow video credits** and **NEVER publish silent slideshows!** Build daily Reels 100% locally on PC using `scripts/fb_reel_maker.py --scenes-json preview/reel-script.json --out preview/reel-<slug>.mp4` from **4 clean 0-credit Flow images** + a **20–25s spoken English news script** (energetic `edge-tts` voiceover + synced word-highlighted captions + subtle background beat).
- **Publishing CLI (Meta Graph API — `$0/mo`):**
  - Verify connection: `python scripts/fb_publish.py verify`
  - Check today's log: `python scripts/fb_publish.py status`
  - Publish photo: `python scripts/fb_publish.py photo --image media/thumbs/<slug>.jpg --caption-file preview/fb-caption.txt --comment-file preview/fb-comment.txt --slug <slug>`
  - Publish Reel: `python scripts/fb_publish.py reel --video preview/reel-<slug>.mp4 --caption-file preview/fb-caption.txt --comment-file preview/fb-comment.txt --slug <slug>`
  - Credentials live ONLY outside the repo at `%USERPROFILE%\.earlyloot-secrets\fb.json` (never commit or print tokens).
- Prioritize **GTA VI** and **MW4 / Warzone** across the 3 daily slots; use **ARC Raiders** only as a fallback when neither GTA VI nor MW4 / Warzone has fresh verifiable news.

## 5. Quality Check Before Publishing
1. Inspect the downloaded image visually before posting.
2. Verify 100% spelling on every text element (`EARLYLOOT`, tag, headline, stat, CTA).
3. Confirm zero official game/studio logos and zero visual artifacts.
4. Pair with a short Facebook caption (1–2 punchy lines + link to the `earlyloot.com` article).
