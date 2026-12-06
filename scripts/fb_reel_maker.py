#!/usr/bin/env python3
"""EarlyLoot 0-Credit Local 9:16 Facebook Reel Maker (1080x1920, 30fps MP4).

Builds punchy vertical gaming news Reels locally on PC from 0-credit Flow images
(or any 16:9 / 3:4 artwork), using Pillow + imageio-ffmpeg. Zero video credits!

Features:
- Smooth Ken Burns pan/zoom motion across 2-4 scenes
- EarlyLoot official header badge (EARLY white + LOOT #7CFF3A lime) + yellow tag
- Bold condensed animated slide headlines (Anton-Regular.ttf) + neon accent bar
- Full-width yellow bottom CTA banner
- Silent AAC audio track included (required by Meta Reels API for smooth playback)

Usage:
    python scripts/fb_reel_maker.py \
      --images img1.jpg img2.jpg img3.jpg \
      --headlines "GTA 6 CHAPTER 4|ONLY 1 IN 10 FINISHED IT|ARE YOU STILL IN LEONIDA?" \
      --badge "DID YOU KNOW?" --game gta6 \
      --cta "Comment YES or NO! Link on EarlyLoot.com" \
      --out preview/reel-gta6.mp4
"""
import argparse
import os
import subprocess
import tempfile
import textwrap
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F_ANTON = os.path.join(ROOT, "static", "fonts", "Anton-Regular.ttf")
F_INTER = os.path.join(ROOT, "static", "fonts", "Inter.ttf")

W, H = 1080, 1920
BG_DARK = (11, 13, 18)
LIME = (124, 255, 58)
YELLOW = (255, 214, 10)
WHITE = (255, 255, 255)

THEMES = {
    "gta6": ((255, 42, 164), (164, 46, 255)),
    "mw4": ((255, 138, 24), (235, 32, 24)),
    "arc-raiders": ((0, 229, 255), (24, 118, 255)),
}


def _cover_resize(img, tw, th):
    img = img.convert("RGB")
    scale = max(tw / img.width, th / img.height)
    nw, nh = int(img.width * scale + 0.5), int(img.height * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    lx = (nw - tw) // 2
    ty = (nh - th) // 2
    return img.crop((lx, ty, lx + tw, ty + th))


def _fit_font(font_path, text, max_w, max_size, min_size=34, stroke=0):
    sz = max_size
    while sz >= min_size:
        f = ImageFont.truetype(font_path, sz)
        b = f.getbbox(text, stroke_width=stroke)
        if (b[2] - b[0]) <= max_w:
            return f
        sz -= 4
    return ImageFont.truetype(font_path, min_size)


def _render_overlay(badge, headline, cta, game="gta6"):
    """Transparent 1080x1920 brand + caption overlay for one Reel scene."""
    c1, _c2 = THEMES.get(game, THEMES["gta6"])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Top & bottom readability gradients
    g_top = Image.linear_gradient("L").rotate(180).resize((W, H))
    g_top = g_top.point(lambda v: int(max(0, v - 185) * 200 / 70))
    sh_top = Image.new("RGBA", (W, H), BG_DARK + (255,))
    sh_top.putalpha(g_top)
    ov.alpha_composite(sh_top)

    g_bot = Image.linear_gradient("L").resize((W, H))
    g_bot = g_bot.point(lambda v: int(max(0, v - 135) * 235 / 120))
    sh_bot = Image.new("RGBA", (W, H), BG_DARK + (255,))
    sh_bot.putalpha(g_bot)
    ov.alpha_composite(sh_bot)

    d = ImageDraw.Draw(ov)

    # Top-left EARLYLOOT pill (safe margin for Reels UI: y=140)
    margin = 48
    top_y = 140
    pill_h = 84
    f_logo = ImageFont.truetype(F_ANTON, 50)
    b1 = f_logo.getbbox("EARLY")
    b2 = f_logo.getbbox("LOOT")
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    logo_w = w1 + 4 + w2
    pw = logo_w + 56
    d.rounded_rectangle(
        (margin, top_y, margin + pw, top_y + pill_h),
        radius=42,
        fill=BG_DARK + (235,),
        outline=LIME + (255,),
        width=4,
    )
    tx = margin + (pw - logo_w) // 2
    ty = top_y + (pill_h - (b1[3] - b1[1])) // 2 - b1[1]
    d.text((tx, ty), "EARLY", font=f_logo, fill=WHITE + (255,))
    d.text((tx + w1 + 4, ty), "LOOT", font=f_logo, fill=LIME + (255,))

    # Top-right yellow badge
    if badge:
        tag = badge.upper().strip()
        f_tag = _fit_font(F_ANTON, tag, 360, 44, min_size=28)
        bt = f_tag.getbbox(tag)
        tw, th = bt[2] - bt[0], bt[3] - bt[1]
        tp_w = max(175, tw + 56)
        tx0 = W - margin - tp_w
        d.rounded_rectangle(
            (tx0, top_y, tx0 + tp_w, top_y + pill_h),
            radius=42,
            fill=YELLOW + (255,),
        )
        d.text(
            (tx0 + (tp_w - tw) // 2 - bt[0], top_y + (pill_h - th) // 2 - bt[1]),
            tag,
            font=f_tag,
            fill=BG_DARK + (255,),
        )

    # Lower-third punchy headline (clear of Facebook Reels bottom UI: y ~ 1220..1520)
    if headline:
        lines = textwrap.wrap(headline.upper().strip(), width=16)
        f_hl = _fit_font(F_ANTON, max(lines, key=len), W - 120, 112, min_size=62, stroke=10)
        line_h = int(f_hl.size * 1.12)
        total_h = len(lines) * line_h
        start_y = 1480 - total_h

        # Glowing accent bar above headline
        bar_w = 240
        bar_x = (W - bar_w) // 2
        d.rounded_rectangle((bar_x, start_y - 30, bar_x + bar_w, start_y - 16), radius=7, fill=c1 + (255,))

        for idx, ln in enumerate(lines):
            b = f_hl.getbbox(ln, stroke_width=10)
            lw = b[2] - b[0]
            lx = (W - lw) // 2 - b[0]
            ly = start_y + idx * line_h
            color = YELLOW if idx == len(lines) - 1 and len(lines) > 1 else WHITE
            d.text((lx + 6, ly + 8), ln, font=f_hl, fill=(0, 0, 0, 220), stroke_width=10, stroke_fill=(0, 0, 0, 220))
            d.text((lx, ly), ln, font=f_hl, fill=color + (255,), stroke_width=10, stroke_fill=(0, 0, 0, 255))

    # Bottom yellow CTA pill (y = 1565..1665, safely above Reels overlay buttons)
    if cta:
        bar_h = 94
        y0 = 1565
        bar_w = W - margin * 2
        d.rounded_rectangle((margin, y0, margin + bar_w, y0 + bar_h), radius=47, fill=YELLOW + (255,))
        f_cta = _fit_font(F_ANTON, cta, bar_w - 64, 44, min_size=26)
        bc = f_cta.getbbox(cta)
        cw, ch = bc[2] - bc[0], bc[3] - bc[1]
        d.text(
            (margin + (bar_w - cw) // 2 - bc[0], y0 + (bar_h - ch) // 2 - bc[1]),
            cta,
            font=f_cta,
            fill=BG_DARK + (255,),
        )

    return ov


def build_reel(images, headlines, out_path, game="gta6", badge="NEWS", cta="Comment below!", secs_per_scene=4.0):
    if not images:
        raise SystemExit("At least 1 image is required.")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    fps = 30
    frames_per_scene = int(secs_per_scene * fps)

    with tempfile.TemporaryDirectory(prefix="earlyloot_reel_") as tmp:
        clip_paths = []
        for i, img_path in enumerate(images):
            if not os.path.exists(img_path):
                raise SystemExit(f"Image not found: {img_path}")
            # Upscale source cleanly to 1350x2400 so zoompan has plenty of crisp headroom
            src = _cover_resize(Image.open(img_path), 1350, 2400)
            src = ImageEnhance.Contrast(src).enhance(1.1)
            src = ImageEnhance.Color(src).enhance(1.15)
            src_file = os.path.join(tmp, f"bg_{i}.png")
            src.save(src_file)

            hl = headlines[i] if i < len(headlines) else (headlines[-1] if headlines else "")
            ov = _render_overlay(badge, hl, cta, game=game)
            ov_file = os.path.join(tmp, f"ov_{i}.png")
            ov.save(ov_file)

            clip_file = os.path.join(tmp, f"clip_{i}.mp4")
            # Alternating subtle Ken Burns zoom-in / pan motion
            if i % 2 == 0:
                zp = f"zoompan=z='min(zoom+0.0012,1.16)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames_per_scene}:s={W}x{H}:fps={fps}"
            else:
                zp = f"zoompan=z='1.15-0.0011*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames_per_scene}:s={W}x{H}:fps={fps}"

            cmd = [
                ffmpeg, "-y",
                "-loop", "1", "-i", src_file,
                "-i", ov_file,
                "-filter_complex", f"[0:v]{zp}[bg];[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map", "[v]",
                "-t", str(secs_per_scene),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                "-r", str(fps),
                clip_file,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            clip_paths.append(clip_file)

        # Concatenate clips + add silent AAC audio track (Meta Reels best practice)
        list_file = os.path.join(tmp, "concat.txt")
        with open(list_file, "w", encoding="utf-8") as lf:
            for cp in clip_paths:
                lf.write(f"file '{cp.replace(os.sep, '/')}'\n")

        total_dur = secs_per_scene * len(clip_paths)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        final_cmd = [
            ffmpeg, "-y",
            "-f", "concat", "-safe", "0", "-i", list_file,
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t", str(total_dur),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            out_path,
        ]
        subprocess.run(final_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"Built 0-credit 9:16 Reel ({total_dur:.1f}s) -> {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="EarlyLoot 0-Credit Local 9:16 Reel Maker")
    ap.add_argument("--images", nargs="+", required=True, help="1-4 image files (from Flow or repo)")
    ap.add_argument("--headlines", required=True, help='Pipe-separated slide headlines, e.g. "Slide 1|Slide 2|Slide 3"')
    ap.add_argument("--game", default="gta6", choices=["gta6", "mw4", "arc-raiders"])
    ap.add_argument("--badge", default="NEWS")
    ap.add_argument("--cta", default="Comment YES or NO!")
    ap.add_argument("--secs", type=float, default=4.0, help="Seconds per scene (default 4.0)")
    ap.add_argument("--out", required=True, help="Output MP4 path")
    args = ap.parse_args()

    build_reel(
        images=args.images,
        headlines=[h.strip() for h in args.headlines.split("|") if h.strip()],
        out_path=args.out,
        game=args.game,
        badge=args.badge,
        cta=args.cta,
        secs_per_scene=args.secs,
    )


if __name__ == "__main__":
    main()
