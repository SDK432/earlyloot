#!/usr/bin/env python3
"""EarlyLoot Boost-Style 9:16 Infographics + Presenter Reel Maker (1080x1920, 30fps MP4).

Designed after the high-retention Boost F1 format:
- Dark tactical grid canvas + bottom hazard/accent strip
- Top EARLYLOOT + category pills + bold punchy headline
- Animated 16:9 hero media viewport (Ken Burns zoom/pan over weapon/gameplay image)
- Clean data cards (side-by-side comparison, TTK bar, or 5-attachment loadout table)
- Stickman presenter cutout with Boost-style speech bubble callout
- Synchronized word-highlighted captions + edge-tts voiceover + dark beat
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb_reel_maker as base  # noqa: E402

W, H = 1080, 1920
BG_DARK = (11, 13, 18)
CARD_BG = (17, 22, 30)
CARD_ALT = (22, 18, 20)
LIME = (124, 255, 58)
YELLOW = (255, 214, 10)
WHITE = (255, 255, 255)
MUTED = (165, 178, 196)


def _draw_grid_bg(accent_c1, accent_c2):
    im = Image.new("RGB", (W, H), BG_DARK)
    d = ImageDraw.Draw(im)
    step = 48
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(22, 27, 36), width=1)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(22, 27, 36), width=1)

    # Top subtle accent bar
    d.rectangle((0, 0, W, 8), fill=accent_c1)

    # Bottom Boost-style hazard/stripe bar
    stripe_y = H - 22
    stripe_w = 54
    for i, x in enumerate(range(-20, W + 40, stripe_w)):
        col = accent_c1 if i % 2 == 0 else accent_c2
        d.polygon([(x, H), (x + 28, stripe_y), (x + 48, stripe_y), (x + 20, H)], fill=col)
    return im


def _fit_text(font_path, text, max_w, max_sz, min_sz=22):
    return base._fit_font(font_path, text, max_w, max_sz, min_size=min_sz)


def _draw_card_base(d, box, accent, fill=CARD_BG):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=20, fill=fill, outline=(48, 56, 70), width=2)
    # Left thick accent stripe like Boost F1 cards
    d.rounded_rectangle((x0, y0 + 10, x0 + 10, y1 - 10), radius=5, fill=accent)


def _render_cards(ov, scene, c1, c2):
    d = ImageDraw.Draw(ov)
    mode = scene.get("layout", "stats")
    card_top = 865

    if mode == "compare":
        left = scene["left_card"]
        right = scene["right_card"]
        cw = 478
        ch = 265
        gap = 28
        x_l = 48
        x_r = x_l + cw + gap
        for cx, card, col in [(x_l, left, c1), (x_r, right, YELLOW)]:
            _draw_card_base(d, (cx, card_top, cx + cw, card_top + ch), col)
            f_tag = _fit_text(base.F_INTER, card["tag"].upper(), cw - 48, 24)
            f_title = _fit_text(base.F_ANTON, card["title"].upper(), cw - 48, 50)
            f_stat = _fit_text(base.F_ANTON, card["stat"].upper(), cw - 48, 42)
            f_sub = _fit_text(base.F_INTER, card.get("sub", ""), cw - 48, 25)
            d.text((cx + 28, card_top + 22), card["tag"].upper(), font=f_tag, fill=col)
            d.text((cx + 28, card_top + 60), card["title"].upper(), font=f_title, fill=WHITE)
            d.text((cx + 28, card_top + 132), card["stat"].upper(), font=f_stat, fill=YELLOW if col == c1 else c1)
            if card.get("sub"):
                d.text((cx + 28, card_top + 202), card["sub"], font=f_sub, fill=MUTED)

    elif mode == "attachments":
        # Full-width Boost-style attachment table + TTK meter
        x0, y0, x1, y1 = 48, card_top, W - 48, card_top + 350
        _draw_card_base(d, (x0, y0, x1, y1), c1)
        header = scene.get("card_title", "META LOADOUT").upper()
        ttk_badge = scene.get("ttk_badge", "").upper()

        f_hdr = _fit_text(base.F_ANTON, header, 580, 40)
        d.text((x0 + 28, y0 + 18), header, font=f_hdr, fill=WHITE)

        if ttk_badge:
            f_tb = _fit_text(base.F_ANTON, ttk_badge, 320, 34)
            bt = f_tb.getbbox(ttk_badge)
            bw = (bt[2] - bt[0]) + 34
            bx = x1 - 24 - bw
            d.rounded_rectangle((bx, y0 + 16, bx + bw, y0 + 66), radius=14, fill=c1)
            d.text((bx + 17, y0 + 22), ttk_badge, font=f_tb, fill=BG_DARK)

        rows = scene.get("rows", [])[:5]
        ry = y0 + 82
        row_h = 48
        for idx, (slot, part) in enumerate(rows):
            if idx % 2 == 0:
                d.rounded_rectangle((x0 + 22, ry, x1 - 22, ry + row_h - 4), radius=10, fill=(25, 32, 44))
            f_slot = _fit_text(base.F_INTER, slot.upper(), 230, 24)
            f_part = _fit_text(base.F_ANTON, part.upper(), 620, 32)
            d.text((x0 + 38, ry + 10), slot.upper(), font=f_slot, fill=c1)
            d.text((x0 + 280, ry + 5), part.upper(), font=f_part, fill=WHITE)
            ry += row_h

    elif mode == "ttk_bar":
        x0, y0, x1, y1 = 48, card_top, W - 48, card_top + 275
        _draw_card_base(d, (x0, y0, x1, y1), YELLOW)
        f_hdr = _fit_text(base.F_ANTON, scene.get("card_title", "TTK COMPARISON (300 HP)").upper(), 880, 38)
        d.text((x0 + 28, y0 + 18), scene.get("card_title", "TTK COMPARISON (300 HP)").upper(), font=f_hdr, fill=WHITE)
        bars = scene.get("bars", [])[:3]
        by = y0 + 82
        for label, val_str, pct, col in bars:
            col = tuple(col)
            f_lbl = _fit_text(base.F_ANTON, label.upper(), 260, 30)
            f_val = _fit_text(base.F_ANTON, val_str.upper(), 160, 30)
            d.text((x0 + 30, by + 6), label.upper(), font=f_lbl, fill=WHITE)
            bar_x0, bar_x1 = x0 + 295, x1 - 185
            d.rounded_rectangle((bar_x0, by + 8, bar_x1, by + 38), radius=12, fill=(32, 40, 54))
            fill_w = max(30, int((bar_x1 - bar_x0) * max(0.1, min(1.0, pct))))
            d.rounded_rectangle((bar_x0, by + 8, bar_x0 + fill_w, by + 38), radius=12, fill=col)
            d.text((bar_x1 + 18, by + 6), val_str.upper(), font=f_val, fill=col)
            by += 60


def _render_scene_overlay(scene, badge, cta, game, progress):
    c1, c2 = base.THEMES.get(game, base.THEMES["mw4"])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    margin = 48
    top_y = 115
    pill_h = 74
    f_logo = ImageFont.truetype(base.F_ANTON, 44)
    b1 = f_logo.getbbox("EARLY")
    b2 = f_logo.getbbox("LOOT")
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    pw = w1 + 4 + w2 + 48
    d.rounded_rectangle((margin, top_y, margin + pw, top_y + pill_h), radius=37, fill=BG_DARK + (240,), outline=LIME + (255,), width=4)
    tx = margin + 24
    ty = top_y + (pill_h - (b1[3] - b1[1])) // 2 - b1[1]
    d.text((tx, ty), "EARLY", font=f_logo, fill=WHITE + (255,))
    d.text((tx + w1 + 4, ty), "LOOT", font=f_logo, fill=LIME + (255,))

    if badge:
        tag = badge.upper().strip()
        f_tag = _fit_text(base.F_ANTON, tag, 380, 38, min_sz=24)
        bt = f_tag.getbbox(tag)
        tw, th = bt[2] - bt[0], bt[3] - bt[1]
        tp_w = max(175, tw + 48)
        tx0 = W - margin - tp_w
        d.rounded_rectangle((tx0, top_y, tx0 + tp_w, top_y + pill_h), radius=37, fill=YELLOW + (255,))
        d.text((tx0 + (tp_w - tw) // 2 - bt[0], top_y + (pill_h - th) // 2 - bt[1]), tag, font=f_tag, fill=BG_DARK + (255,))

    # Big Boost-style scene headline
    headline = scene.get("headline", "").upper().strip()
    if headline:
        f_hl = _fit_text(base.F_ANTON, headline, W - 96, 62, min_sz=38)
        bh = f_hl.getbbox(headline)
        hw = bh[2] - bh[0]
        d.text(((W - hw) // 2 - bh[0], 212), headline, font=f_hl, fill=WHITE + (255,))

    # Viewport border frame (y=295..845, w=984, h=550 -> 16:9)
    vx0, vy0, vx1, vy1 = 48, 295, W - 48, 845
    d.rounded_rectangle((vx0 - 3, vy0 - 3, vx1 + 3, vy1 + 3), radius=24, outline=c1 + (255,), width=4)

    # Data cards
    _render_cards(ov, scene, c1, c2)

    # Stickman presenter bottom-left + Boost speech bubble
    pres_path = scene.get("presenter")
    if pres_path and os.path.exists(pres_path):
        pres = Image.open(pres_path).convert("RGBA")
        target_h = 345
        scale = target_h / pres.height
        pres = pres.resize((int(pres.width * scale), target_h), Image.LANCZOS)
        px = 42
        py = 1230
        ov.alpha_composite(pres, (px, py))

        bubble = (scene.get("bubble") or "").strip()
        if bubble:
            bx0, by0, bx1, by1 = px + pres.width + 18, py + 14, W - 48, py + 146
            # Speech pointer triangle
            d.polygon([(bx0 - 26, py + 84), (bx0 + 4, py + 60), (bx0 + 4, py + 104)], fill=WHITE + (255,))
            d.rounded_rectangle((bx0, by0, bx1, by1), radius=22, fill=WHITE + (255,), outline=c1 + (255,), width=5)
            b_title = scene.get("bubble_title", "META STAT").upper()
            f_bt = _fit_text(base.F_ANTON, b_title, bx1 - bx0 - 44, 34)
            f_bb = _fit_text(base.F_INTER, bubble, bx1 - bx0 - 44, 27)
            d.text((bx0 + 24, by0 + 18), b_title, font=f_bt, fill=c2 + (255,))
            d.text((bx0 + 24, by0 + 64), bubble, font=f_bb, fill=BG_DARK + (255,))

    # Progress bar above CTA
    bar_total = 340
    pbx = (W - bar_total) // 2
    pby = 1585
    d.rounded_rectangle((pbx, pby, pbx + bar_total, pby + 8), radius=4, fill=(255, 255, 255, 65))
    d.rounded_rectangle((pbx, pby, pbx + max(24, int(bar_total * progress)), pby + 8), radius=4, fill=c1 + (255,))

    # Bottom yellow CTA pill
    if cta:
        y0, bar_h = 1612, 86
        bar_w = W - margin * 2
        d.rounded_rectangle((margin, y0, margin + bar_w, y0 + bar_h), radius=43, fill=YELLOW + (255,))
        f_cta = _fit_text(base.F_ANTON, cta.upper().strip(), bar_w - 64, 40, min_sz=24)
        bc = f_cta.getbbox(cta.upper().strip())
        cw, ch = bc[2] - bc[0], bc[3] - bc[1]
        d.text((margin + (bar_w - cw) // 2 - bc[0], y0 + (bar_h - ch) // 2 - bc[1]), cta.upper().strip(), font=f_cta, fill=BG_DARK + (255,))

    return ov


def _render_caption_box(chunk_words, active_idx, box_w=800, box_h=175, highlight_color=YELLOW):
    im = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tokens = [w[2].upper().strip() for w in chunk_words]
    full_line = " ".join(tokens)
    font = base._fit_font(base.F_ANTON, full_line, box_w - 60, 72, min_size=40, stroke=8)
    space_w = font.getbbox(" ")[2] - font.getbbox(" ")[0]
    widths = [font.getbbox(tok, stroke_width=8)[2] - font.getbbox(tok, stroke_width=8)[0] for tok in tokens]
    total_w = sum(widths) + space_w * max(0, len(tokens) - 1)
    sample_b = font.getbbox("MW4!", stroke_width=8)
    text_h = sample_b[3] - sample_b[1]
    x = (box_w - total_w) // 2
    y = (box_h - text_h) // 2 - sample_b[1]
    pad_x, pad_y = 26, 16
    d.rounded_rectangle(
        (max(8, x - pad_x), max(8, (box_h - text_h) // 2 - pad_y),
         min(box_w - 8, x + total_w + pad_x), min(box_h - 8, (box_h + text_h) // 2 + pad_y)),
        radius=20,
        fill=(11, 13, 18, 195),
    )
    for idx, tok in enumerate(tokens):
        col = highlight_color if idx == active_idx else WHITE
        d.text((x + 5, y + 6), tok, font=font, fill=(0, 0, 0, 230), stroke_width=8, stroke_fill=(0, 0, 0, 230))
        d.text((x, y), tok, font=font, fill=col + (255,), stroke_width=8, stroke_fill=(0, 0, 0, 255))
        x += widths[idx] + space_w
    return im


def build_boost_reel(scenes, out_path, game="mw4", badge="WARZONE · META", cta="Save this loadout! Link in first comment",
                     voice=base.DEFAULT_VOICE, rate=base.DEFAULT_RATE):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    fps = 30
    c1, c2 = base.THEMES.get(game, base.THEMES["mw4"])
    bg_grid = _draw_grid_bg(c1, c2)

    with tempfile.TemporaryDirectory(prefix="earlyloot_boost_reel_") as tmp:
        bg_grid_file = os.path.join(tmp, "grid.png")
        bg_grid.save(bg_grid_file)

        clip_paths = []
        voice_wavs = []
        cut_times = []
        elapsed = 0.0
        total_scenes = len(scenes)

        for i, sc in enumerate(scenes):
            img_path = sc["image"]
            narration = sc["narration"].strip()
            mp3_file = os.path.join(tmp, f"voice_{i}.mp3")
            words = base._synth_tts(narration, mp3_file, voice=voice, rate=rate)
            raw_dur = base._probe_duration(ffmpeg, mp3_file)
            if raw_dur <= 0.2 and words:
                raw_dur = words[-1][0] + words[-1][1] + 0.2
            scene_dur = round(max(2.8, raw_dur + 0.30), 2)
            frames = int(round(scene_dur * fps))

            wav_file = os.path.join(tmp, f"voice_{i}.wav")
            subprocess.run([
                ffmpeg, "-y", "-i", mp3_file,
                "-af", f"apad=whole_dur={scene_dur:.3f}",
                "-ar", "44100", "-ac", "2", wav_file,
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            voice_wavs.append(wav_file)

            # Prepare 16:9 viewport image (1280x720 headroom for smooth zoom inside 984x550 viewport)
            vp = base._cover_resize(Image.open(img_path), 1280, 720)
            vp = ImageEnhance.Contrast(vp).enhance(1.10)
            vp = ImageEnhance.Color(vp).enhance(1.12)
            vp_file = os.path.join(tmp, f"vp_{i}.png")
            vp.save(vp_file)

            ov = _render_scene_overlay(sc, badge, cta, game, (i + 1) / total_scenes)
            ov_file = os.path.join(tmp, f"ov_{i}.png")
            ov.save(ov_file)

            chunks = base._group_words_into_chunks(words, max_words=3, max_chars=18)
            cap_inputs = []
            cap_timings = []
            for ci, ch in enumerate(chunks):
                for wi, w in enumerate(ch):
                    t0 = w[0]
                    t1 = max(t0 + 0.06, ch[wi + 1][0]) if wi + 1 < len(ch) else (
                        max(t0 + 0.15, chunks[ci + 1][0][0]) if ci + 1 < len(chunks) else scene_dur
                    )
                    strip = _render_caption_box(ch, wi, box_w=800, box_h=175, highlight_color=YELLOW)
                    cf = os.path.join(tmp, f"cap_{i}_{ci}_{wi}.png")
                    strip.save(cf)
                    cap_inputs.append(cf)
                    cap_timings.append((t0, t1))

            # Animated zoompan inside 984x550 viewport, placed at (48, 295) over grid bg
            if i % 2 == 0:
                zp = f"zoompan=z='1+0.12*on/{frames}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={frames}:s=984x550:fps={fps}"
            else:
                zp = f"zoompan=z='1.12-0.12*on/{frames}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={frames}:s=984x550:fps={fps}"

            cmd = [
                ffmpeg, "-y",
                "-loop", "1", "-t", f"{scene_dur:.3f}", "-i", bg_grid_file,
                "-loop", "1", "-t", f"{scene_dur:.3f}", "-i", vp_file,
                "-loop", "1", "-t", f"{scene_dur:.3f}", "-i", ov_file,
            ]
            for cf in cap_inputs:
                cmd += ["-loop", "1", "-t", f"{scene_dur:.3f}", "-i", cf]

            fc_parts = [
                f"[1:v]{zp},format=rgba[vp]",
                "[0:v][vp]overlay=48:295:shortest=1[with_vp]",
                "[with_vp][2:v]overlay=0:0:shortest=1[base]",
            ]
            last = "base"
            for idx, (t0, t1) in enumerate(cap_timings):
                in_idx = 3 + idx
                nxt = f"c{idx}"
                # Captions sit cleanly in the right-bottom zone next to presenter & above progress bar
                fc_parts.append(
                    f"[{last}][{in_idx}:v]overlay=232:1395:enable='between(t,{t0:.3f},{t1:.3f})'[{nxt}]"
                )
                last = nxt
            fc_parts.append(f"[{last}]format=yuv420p[vout]")

            clip_file = os.path.join(tmp, f"clip_{i}.mp4")
            cmd += [
                "-filter_complex", ";".join(fc_parts),
                "-map", "[vout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-r", str(fps), "-t", f"{scene_dur:.3f}",
                clip_file,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            clip_paths.append(clip_file)

            elapsed += scene_dur
            if i < total_scenes - 1:
                cut_times.append(elapsed)

        # Concat video + voice + beat
        vid_list = os.path.join(tmp, "vlist.txt")
        with open(vid_list, "w", encoding="utf-8") as vf:
            for cp in clip_paths:
                vf.write(f"file '{cp.replace(os.sep, '/')}'\n")
        silent_vid = os.path.join(tmp, "silent.mp4")
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", vid_list, "-c", "copy", silent_vid],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        aud_list = os.path.join(tmp, "alist.txt")
        with open(aud_list, "w", encoding="utf-8") as af:
            for vw in voice_wavs:
                af.write(f"file '{vw.replace(os.sep, '/')}'\n")
        full_voice = os.path.join(tmp, "full_voice.wav")
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", aud_list, "-c", "copy", full_voice],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        bg_beat = os.path.join(tmp, "beat.wav")
        base._generate_bg_beat_wav(bg_beat, elapsed, cut_times=cut_times, game=game)

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        subprocess.run([
            ffmpeg, "-y",
            "-i", silent_vid,
            "-i", full_voice,
            "-i", bg_beat,
            "-filter_complex",
            "[1:a]highpass=f=85,acompressor=threshold=-16dB:ratio=3:attack=5:release=60,volume=1.25[vox];"
            "[2:a]volume=0.30[bed];"
            "[vox][bed]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            out_path,
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Built Boost-style Reel -> {out_path} ({elapsed:.1f}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    with open(args.spec, encoding="utf-8") as fh:
        data = json.load(fh)
    build_boost_reel(
        data["scenes"],
        args.out,
        game=data.get("game", "mw4"),
        badge=data.get("badge", "WARZONE · META"),
        cta=data.get("cta", "Save this class! Link in first comment"),
        voice=data.get("voice", base.DEFAULT_VOICE),
        rate=data.get("rate", base.DEFAULT_RATE),
    )


if __name__ == "__main__":
    main()
