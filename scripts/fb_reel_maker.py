#!/usr/bin/env python3
"""EarlyLoot 0-Credit Local 9:16 Narrated Facebook Reel Maker (1080x1920, 30fps MP4).

Builds high-retention vertical gaming news Reels 100% locally on PC at $0 and 0 Flow credits:
- Energetic English neural voiceover via edge-tts (WordBoundary millisecond timestamps)
- Dynamic word-highlighted synchronized captions (Anton-Regular.ttf, yellow active word pop)
- 3-5 clean Flow illustrated scenes with alternating Ken Burns zoom/pan camera motion
- EarlyLoot official header badge (EARLY white + LOOT #7CFF3A lime), yellow tag, scene kicker & CTA pill
- Broadcast-cleaned voice + subtle locally synthesized dark electronic beat + scene whooshes

Usage (recommended narrated mode):
    python scripts/fb_reel_maker.py --scenes-json preview/reel-script.json --out preview/reel.mp4

Legacy silent fallback still accepted (--images + --headlines), though narrated --scenes-json is standard.
"""
import argparse
import asyncio
import json
import math
import os
import re
import struct
import subprocess
import tempfile
import textwrap
import wave
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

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

DEFAULT_VOICE = "en-US-BrianMultilingualNeural"
DEFAULT_RATE = "+8%"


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


def _probe_duration(ffmpeg, media_path):
    """Parse exact duration in seconds using ffmpeg -i stderr."""
    p = subprocess.run([ffmpeg, "-i", media_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def _synth_tts_async(text, out_mp3, voice, rate):
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as fh:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append((start_s, max(0.08, dur_s), chunk["text"]))
    return words


def _synth_tts(text, out_mp3, voice=DEFAULT_VOICE, rate=DEFAULT_RATE):
    return asyncio.run(_synth_tts_async(text, out_mp3, voice, rate))


def _render_base_overlay(badge, kicker, cta, game="gta6", progress=0.0):
    """Static per-scene transparent 1080x1920 brand frame (header, kicker pill, bottom CTA, progress bar)."""
    c1, _c2 = THEMES.get(game, THEMES["gta6"])
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Top & bottom readability vignettes
    g_top = Image.linear_gradient("L").rotate(180).resize((W, H))
    g_top = g_top.point(lambda v: int(max(0, v - 190) * 195 / 65))
    sh_top = Image.new("RGBA", (W, H), BG_DARK + (255,))
    sh_top.putalpha(g_top)
    ov.alpha_composite(sh_top)

    g_bot = Image.linear_gradient("L").resize((W, H))
    g_bot = g_bot.point(lambda v: int(max(0, v - 125) * 235 / 130))
    sh_bot = Image.new("RGBA", (W, H), BG_DARK + (255,))
    sh_bot.putalpha(g_bot)
    ov.alpha_composite(sh_bot)

    d = ImageDraw.Draw(ov)

    # Top-left EARLYLOOT pill (safe margin for Reels UI: y=135)
    margin = 48
    top_y = 135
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

    # Scene kicker pill above dynamic captions (y=1145)
    if kicker:
        kt = kicker.upper().strip()
        f_k = _fit_font(F_ANTON, kt, W - 180, 46, min_size=30)
        bk = f_k.getbbox(kt)
        kw, kh = bk[2] - bk[0], bk[3] - bk[1]
        kp_w = kw + 54
        kp_h = 68
        kx0 = (W - kp_w) // 2
        ky0 = 1140
        d.rounded_rectangle(
            (kx0, ky0, kx0 + kp_w, ky0 + kp_h),
            radius=16,
            fill=BG_DARK + (225,),
            outline=c1 + (255,),
            width=4,
        )
        d.text(
            (kx0 + (kp_w - kw) // 2 - bk[0], ky0 + (kp_h - kh) // 2 - bk[1]),
            kt,
            font=f_k,
            fill=WHITE + (255,),
        )

    # Subtle scene progress bar right under kicker
    bar_total = 320
    bx0 = (W - bar_total) // 2
    by0 = 1226
    d.rounded_rectangle((bx0, by0, bx0 + bar_total, by0 + 10), radius=5, fill=(255, 255, 255, 65))
    fill_w = max(24, int(bar_total * max(0.05, min(1.0, progress))))
    d.rounded_rectangle((bx0, by0, bx0 + fill_w, by0 + 10), radius=5, fill=c1 + (255,))

    # Bottom yellow CTA pill (y=1565..1659, safely clear of Reels UI)
    if cta:
        bar_h = 92
        y0 = 1565
        bar_w = W - margin * 2
        d.rounded_rectangle((margin, y0, margin + bar_w, y0 + bar_h), radius=46, fill=YELLOW + (255,))
        f_cta = _fit_font(F_ANTON, cta.upper().strip(), bar_w - 64, 42, min_size=24)
        bc = f_cta.getbbox(cta.upper().strip())
        cw, ch = bc[2] - bc[0], bc[3] - bc[1]
        d.text(
            (margin + (bar_w - cw) // 2 - bc[0], y0 + (bar_h - ch) // 2 - bc[1]),
            cta.upper().strip(),
            font=f_cta,
            fill=BG_DARK + (255,),
        )

    return ov


def _group_words_into_chunks(words, max_words=3, max_chars=20):
    """Group word timestamps into punchy 2-3 word caption chunks."""
    chunks = []
    cur = []
    cur_len = 0
    for w in words:
        txt = w[2].strip()
        if not txt:
            continue
        add_len = len(txt) + (1 if cur else 0)
        if cur and (len(cur) >= max_words or cur_len + add_len > max_chars):
            chunks.append(cur)
            cur = [w]
            cur_len = len(txt)
        else:
            cur.append(w)
            cur_len += add_len
        if txt[-1] in ".?!,:;" and len(cur) >= 2:
            chunks.append(cur)
            cur = []
            cur_len = 0
    if cur:
        chunks.append(cur)
    return chunks


def _render_caption_strip(chunk_words, active_idx, highlight_color=YELLOW):
    """Render a 1080x270 RGBA dynamic subtitle strip highlighting active_idx."""
    strip_h = 270
    im = Image.new("RGBA", (W, strip_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    tokens = [w[2].upper().strip() for w in chunk_words]
    full_line = " ".join(tokens)
    font = _fit_font(F_ANTON, full_line, W - 110, 96, min_size=54, stroke=10)

    # Measure each token width with space
    space_w = font.getbbox(" ")[2] - font.getbbox(" ")[0]
    widths = [font.getbbox(tok, stroke_width=10)[2] - font.getbbox(tok, stroke_width=10)[0] for tok in tokens]
    total_w = sum(widths) + space_w * max(0, len(tokens) - 1)
    sample_b = font.getbbox("MW4!", stroke_width=10)
    text_h = sample_b[3] - sample_b[1]

    x = (W - total_w) // 2
    y = (strip_h - text_h) // 2 - sample_b[1]

    # Subtle dark pill behind captions for instant legibility over bright explosions/snow
    pad_x, pad_y = 34, 22
    d.rounded_rectangle(
        (max(24, x - pad_x), max(10, (strip_h - text_h) // 2 - pad_y),
         min(W - 24, x + total_w + pad_x), min(strip_h - 10, (strip_h + text_h) // 2 + pad_y)),
        radius=26,
        fill=(11, 13, 18, 175),
    )

    for idx, tok in enumerate(tokens):
        col = highlight_color if idx == active_idx else WHITE
        # Shadow
        d.text((x + 6, y + 8), tok, font=font, fill=(0, 0, 0, 230), stroke_width=10, stroke_fill=(0, 0, 0, 230))
        # Main bold text
        d.text((x, y), tok, font=font, fill=col + (255,), stroke_width=10, stroke_fill=(0, 0, 0, 255))
        x += widths[idx] + space_w

    return im


def _generate_bg_beat_wav(out_wav, duration_sec, cut_times=None, game="mw4"):
    """Synthesize a clean, subtle, copyright-free dark gaming news pulse bed + soft cut whooshes."""
    sr = 22050
    n_samples = int(sr * (duration_sec + 0.5))
    cut_times = cut_times or []

    # Game-appropriate dark minor root progression (4-bar loop at ~114 BPM)
    bpm = 116.0 if game == "mw4" else (110.0 if game == "gta6" else 104.0)
    beat_sec = 60.0 / bpm
    roots = [55.0, 55.0, 43.65, 49.0]  # A1, A1, F1, G1 (dark cinematic gaming tension)
    if game == "gta6":
        roots = [65.41, 58.27, 51.91, 58.27]  # C2, Bb1, Ab1, Bb1 (synthwave Vice City vibe)
    elif game == "arc-raiders":
        roots = [49.0, 49.0, 61.74, 55.0]  # G1, G1, B1, A1 (sci-fi extraction tension)

    buf = bytearray()
    rng = 0x12345678
    for i in range(n_samples):
        t = i / sr
        beat_idx = int(t / beat_sec)
        beat_phase = (t % beat_sec) / beat_sec
        bar_idx = (beat_idx // 4) % len(roots)
        f0 = roots[bar_idx]

        # Warm sub-bass pulse on every beat
        env_bass = math.exp(-beat_phase * 3.8)
        bass = (0.55 * math.sin(2.0 * math.pi * f0 * t)
                + 0.25 * math.sin(2.0 * math.pi * f0 * 2.0 * t)) * env_bass

        # Soft synth pad chord (root + minor 3rd + 5th an octave up)
        pad_f1 = f0 * 2.0
        pad_f2 = pad_f1 * 1.1892  # minor 3rd
        pad_f3 = pad_f1 * 1.4983  # fifth
        pad_lfo = 0.7 + 0.3 * math.sin(2.0 * math.pi * 0.25 * t)
        pad = 0.14 * pad_lfo * (
            math.sin(2.0 * math.pi * pad_f1 * t)
            + 0.7 * math.sin(2.0 * math.pi * pad_f2 * t)
            + 0.6 * math.sin(2.0 * math.pi * pad_f3 * t)
        )

        # Subtle kick thump on beats 0 and 2
        kick = 0.0
        if beat_idx % 2 == 0 and beat_phase < 0.22:
            kf = 110.0 * math.exp(-beat_phase * 18.0) + 38.0
            kick = 0.45 * math.sin(2.0 * math.pi * kf * beat_phase) * math.exp(-beat_phase * 14.0)

        # Soft filtered noise hat on offbeats
        rng = (1664525 * rng + 1013904223) & 0xFFFFFFFF
        noise = ((rng / 0xFFFFFFFF) * 2.0 - 1.0)
        hat_phase = ((t + beat_sec * 0.5) % beat_sec) / beat_sec
        hat = 0.05 * noise * math.exp(-hat_phase * 45.0) if hat_phase < 0.08 else 0.0

        # Subtle transition whoosh at scene cuts
        whoosh = 0.0
        for ct in cut_times:
            dt = t - ct
            if -0.18 <= dt <= 0.18:
                w_env = math.cos((dt / 0.18) * (math.pi / 2.0)) ** 2
                whoosh += 0.22 * noise * w_env

        # Global fade in/out
        fade = 1.0
        if t < 0.4:
            fade = t / 0.4
        elif t > duration_sec - 0.7:
            fade = max(0.0, (duration_sec - t) / 0.7)

        val = (bass + pad + kick + hat + whoosh) * 0.42 * fade
        val = max(-0.95, min(0.95, val))
        s = int(val * 32767)
        buf += struct.pack("<hh", s, s)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)


def build_narrated_reel(scenes, out_path, game="mw4", badge="NEWS", cta="Comment below! Link in first comment",
                        voice=DEFAULT_VOICE, rate=DEFAULT_RATE):
    if not scenes:
        raise SystemExit("At least 1 scene is required.")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    fps = 30
    c1, _c2 = THEMES.get(game, THEMES["mw4"])

    with tempfile.TemporaryDirectory(prefix="earlyloot_narrated_reel_") as tmp:
        clip_paths = []
        voice_wavs = []
        cut_times = []
        elapsed = 0.0
        total_scenes = len(scenes)

        for i, sc in enumerate(scenes):
            img_path = sc["image"]
            narration = (sc.get("narration") or "").strip()
            kicker = (sc.get("kicker") or "").strip()
            if not os.path.exists(img_path):
                raise SystemExit(f"Image not found: {img_path}")
            if not narration:
                raise SystemExit(f"Scene {i} is missing 'narration' text.")

            # 1. Synthesize energetic voiceover + exact word timestamps
            mp3_file = os.path.join(tmp, f"voice_{i}.mp3")
            words = _synth_tts(narration, mp3_file, voice=voice, rate=rate)
            raw_dur = _probe_duration(ffmpeg, mp3_file)
            if raw_dur <= 0.2 and words:
                raw_dur = words[-1][0] + words[-1][1] + 0.2
            scene_dur = round(max(2.6, raw_dur + 0.30), 2)
            frames = int(round(scene_dur * fps))

            # Convert scene voice to padded 44.1kHz stereo WAV so concat is seamless
            wav_file = os.path.join(tmp, f"voice_{i}.wav")
            subprocess.run([
                ffmpeg, "-y", "-i", mp3_file,
                "-af", f"apad=whole_dur={scene_dur:.3f}",
                "-ar", "44100", "-ac", "2", wav_file,
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            voice_wavs.append(wav_file)

            # 2. Upscale scene image cleanly for crisp Ken Burns headroom
            src = _cover_resize(Image.open(img_path), 1350, 2400)
            src = ImageEnhance.Contrast(src).enhance(1.10)
            src = ImageEnhance.Color(src).enhance(1.16)
            src_file = os.path.join(tmp, f"bg_{i}.png")
            src.save(src_file)

            # 3. Render static brand + kicker + CTA overlay
            ov = _render_base_overlay(badge, kicker, cta, game=game, progress=(i + 1) / total_scenes)
            ov_file = os.path.join(tmp, f"ov_{i}.png")
            ov.save(ov_file)

            # 4. Render synced word-highlighted caption PNG strips
            chunks = _group_words_into_chunks(words, max_words=3, max_chars=19)
            cap_inputs = []
            cap_timings = []
            for ci, ch in enumerate(chunks):
                for wi, w in enumerate(ch):
                    t0 = w[0]
                    # Hold highlight until next word starts (or chunk end + 0.15s)
                    if wi + 1 < len(ch):
                        t1 = max(t0 + 0.06, ch[wi + 1][0])
                    elif ci + 1 < len(chunks):
                        t1 = max(t0 + 0.08, chunks[ci + 1][0][0])
                    else:
                        t1 = min(scene_dur, t0 + w[1] + 0.22)
                    strip = _render_caption_strip(ch, wi, highlight_color=YELLOW)
                    sf = os.path.join(tmp, f"cap_{i}_{ci}_{wi}.png")
                    strip.save(sf)
                    cap_inputs.append(sf)
                    cap_timings.append((t0, t1))

            # 5. Alternating Ken Burns camera motion
            mode = i % 4
            if mode == 0:
                zp = f"zoompan=z='min(zoom+0.0011,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps}"
            elif mode == 1:
                zp = f"zoompan=z='max(1.01,1.15-0.0010*on)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps}"
            elif mode == 2:
                zp = f"zoompan=z='1.12':x='(iw-iw/zoom)*min(1,on/{max(1, frames)})':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps}"
            else:
                zp = f"zoompan=z='1.12':x='(iw-iw/zoom)*max(0,1-on/{max(1, frames)})':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps}"

            # Build ffmpeg filter graph chaining base overlay + timed caption strips
            # Note: zoompan generates exact `frames` frames from a single input image;
            # static PNG overlays use eof_action=repeat (NEVER shortest=1, which stops after 1 frame!)
            cmd = [ffmpeg, "-y", "-i", src_file, "-i", ov_file]
            for cf in cap_inputs:
                cmd += ["-i", cf]

            fg_parts = [f"[0:v]{zp}[bg]", "[bg][1:v]overlay=0:0:eof_action=repeat[v0]"]
            prev = "v0"
            for k, (t0, t1) in enumerate(cap_timings):
                in_idx = k + 2
                nxt = f"v{k + 1}"
                fg_parts.append(
                    f"[{prev}][{in_idx}:v]overlay=0:1255:eof_action=repeat:enable='between(t,{t0:.3f},{t1:.3f})'[{nxt}]"
                )
                prev = nxt
            fg_parts.append(f"[{prev}]format=yuv420p[vout]")

            clip_file = os.path.join(tmp, f"clip_{i}.mp4")
            cmd += [
                "-filter_complex", ";".join(fg_parts),
                "-map", "[vout]",
                "-t", f"{scene_dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-maxrate", "1400k", "-bufsize", "2800k",
                "-r", str(fps),
                clip_file,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            clip_paths.append(clip_file)

            if i > 0:
                cut_times.append(elapsed)
            elapsed += scene_dur

        # 6. Concatenate video clips + voiceover tracks
        v_list = os.path.join(tmp, "vconcat.txt")
        with open(v_list, "w", encoding="utf-8") as lf:
            for cp in clip_paths:
                lf.write(f"file '{cp.replace(os.sep, '/')}'\n")

        a_list = os.path.join(tmp, "aconcat.txt")
        with open(a_list, "w", encoding="utf-8") as lf:
            for vw in voice_wavs:
                lf.write(f"file '{vw.replace(os.sep, '/')}'\n")

        voice_full = os.path.join(tmp, "voice_full.wav")
        subprocess.run([
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", a_list,
            "-c:a", "pcm_s16le", voice_full,
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 7. Synthesize subtle dark gaming pulse music bed + scene cut whooshes
        music_wav = os.path.join(tmp, "music_bed.wav")
        _generate_bg_beat_wav(music_wav, elapsed, cut_times=cut_times, game=game)

        # 8. Final master mux: punchy compressed voice + soft low-passed music bed
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        final_cmd = [
            ffmpeg, "-y",
            "-f", "concat", "-safe", "0", "-i", v_list,
            "-i", voice_full,
            "-i", music_wav,
            "-filter_complex",
            "[1:a]highpass=f=85,acompressor=threshold=-16dB:ratio=3.5:attack=5:release=80,volume=1.35[vo];"
            "[2:a]lowpass=f=1800,volume=0.22[bg];"
            "[vo][bg]amix=inputs=2:duration=first:dropout_transition=1,alimiter=limit=0.92[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-t", f"{elapsed:.3f}",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            out_path,
        ]
        subprocess.run(final_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"Built 0-credit narrated 9:16 Reel ({elapsed:.1f}s, {len(scenes)} scenes, voice={voice}) -> {out_path}")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="EarlyLoot 0-Credit Local 9:16 Narrated Reel Maker")
    ap.add_argument("--scenes-json", default="", help="JSON file with game, badge, voice, cta, and narrated scenes")
    ap.add_argument("--images", nargs="+", default=[], help="Legacy mode: 1-5 image files")
    ap.add_argument("--headlines", default="", help="Legacy mode: pipe-separated narration/headlines")
    ap.add_argument("--game", default="mw4", choices=["gta6", "mw4", "arc-raiders"])
    ap.add_argument("--badge", default="NEWS")
    ap.add_argument("--cta", default="Comment below! Link in first comment")
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--rate", default=DEFAULT_RATE)
    ap.add_argument("--out", required=True, help="Output MP4 path")
    args = ap.parse_args()

    if args.scenes_json:
        with open(args.scenes_json, encoding="utf-8") as fh:
            cfg = json.load(fh)
        build_narrated_reel(
            scenes=cfg["scenes"],
            out_path=args.out,
            game=cfg.get("game", args.game),
            badge=cfg.get("badge", args.badge),
            cta=cfg.get("cta", args.cta),
            voice=cfg.get("voice", args.voice),
            rate=cfg.get("rate", args.rate),
        )
    else:
        if not args.images or not args.headlines:
            raise SystemExit("Pass --scenes-json (recommended) or both --images and --headlines.")
        lines = [h.strip() for h in args.headlines.split("|") if h.strip()]
        scenes = [
            {"image": img, "kicker": "", "narration": lines[i] if i < len(lines) else lines[-1]}
            for i, img in enumerate(args.images)
        ]
        build_narrated_reel(
            scenes=scenes,
            out_path=args.out,
            game=args.game,
            badge=args.badge,
            cta=args.cta,
            voice=args.voice,
            rate=args.rate,
        )


if __name__ == "__main__":
    main()
