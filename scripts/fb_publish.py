#!/usr/bin/env python3
"""EarlyLoot Meta Graph API publisher for Facebook Pages (Photos 16:9 + Reels 9:16).

Pure Python stdlib (no extra pip dependencies).
Credentials live OUTSIDE the git repository (never committed):
    Default path: %USERPROFILE%\\.earlyloot-secrets\\fb.json
    Override via: EARLYLOOT_FB_SECRETS env var

Supported commands:
    python scripts/fb_publish.py setup-template
    python scripts/fb_publish.py exchange-token --app-id ID --app-secret SECRET --user-token TOKEN [--page-name EarlyLoot]
    python scripts/fb_publish.py verify
    python scripts/fb_publish.py status
    python scripts/fb_publish.py photo --image path.jpg --caption "..." [--comment "Full story: https://..."] [--slug ...] [--schedule "2026-12-06 15:00"]
    python scripts/fb_publish.py reel --video path.mp4 --caption "..." [--comment "Full story: https://..."] [--slug ...] [--schedule "2026-12-06 18:00"]
"""
import argparse
import csv
import datetime
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(ROOT, "content", "fb-published-log.csv")
DEFAULT_SECRETS = os.path.join(os.path.expanduser("~"), ".earlyloot-secrets", "fb.json")
GRAPH_VERSION = "v22.0"
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"
RUPLOAD_BASE = f"https://rupload.facebook.com/video-upload/{GRAPH_VERSION}"
TZ_LOCAL = datetime.timezone(datetime.timedelta(hours=-5))  # America/Guayaquil (UTC-5)


def secrets_path():
    return os.environ.get("EARLYLOOT_FB_SECRETS") or DEFAULT_SECRETS


def load_secrets():
    p = secrets_path()
    if not os.path.exists(p):
        raise SystemExit(
            f"Secrets file not found: {p}\n"
            "Run `python scripts/fb_publish.py setup-template` or `exchange-token` first."
        )
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    if not data.get("page_id") or not data.get("page_access_token"):
        raise SystemExit(f"Missing 'page_id' or 'page_access_token' in {p}")
    return data


def save_secrets(data):
    p = secrets_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return p


def _http_json(url, method="GET", data=None, headers=None, timeout=120):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
            msg = parsed.get("error", {}).get("message") or body
        except Exception:
            msg = body
        raise SystemExit(f"Meta API error (HTTP {err.code}): {msg}")


def _multipart_encode(fields, files):
    boundary = f"----EarlyLootBoundary{uuid.uuid4().hex}"
    chunks = []
    for k, v in fields.items():
        if v is None:
            continue
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
        chunks.append(f"{v}\r\n".encode("utf-8"))
    for field_name, file_path in files.items():
        filename = os.path.basename(file_path)
        ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8")
        )
        chunks.append(f"Content-Type: {ctype}\r\n\r\n".encode())
        with open(file_path, "rb") as fh:
            chunks.append(fh.read())
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    body = b"".join(chunks)
    content_type = f"multipart/form-data; boundary={boundary}"
    return body, content_type


def _parse_schedule_ts(schedule_str):
    if not schedule_str:
        return None
    dt = datetime.datetime.strptime(schedule_str.strip(), "%Y-%m-%d %H:%M")
    dt = dt.replace(tzinfo=TZ_LOCAL)
    now = datetime.datetime.now(TZ_LOCAL)
    diff = (dt - now).total_seconds()
    if diff < 600:
        raise SystemExit("Scheduled time must be at least 10 minutes in the future (Meta API rule).")
    if diff > 30 * 86400:
        raise SystemExit("Scheduled time must be within 30 days.")
    return int(dt.timestamp())


def _append_log(kind, slug, post_id, scheduled_for, caption):
    exists = os.path.exists(LOG_PATH)
    now_local = datetime.datetime.now(TZ_LOCAL)
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["date", "time", "type", "slug", "post_id", "scheduled_for", "caption_preview"])
        w.writerow([
            now_local.strftime("%Y-%m-%d"),
            now_local.strftime("%H:%M"),
            kind,
            slug or "",
            post_id or "",
            scheduled_for or "now",
            (caption or "").replace("\n", " ")[:120],
        ])


def _post_comment(target_id, comment_text, token, page_id="", fallback_ids=None):
    if not comment_text:
        return None
    candidates = [target_id]
    if page_id and target_id and "_" not in str(target_id):
        candidates.append(f"{page_id}_{target_id}")
    for fid in (fallback_ids or []):
        if fid and fid not in candidates:
            candidates.append(fid)
    last_err = None
    for cid_target in candidates:
        payload = urllib.parse.urlencode({"message": comment_text, "access_token": token}).encode("utf-8")
        try:
            res = _http_json(f"{GRAPH_BASE}/{cid_target}/comments", method="POST", data=payload)
            return res.get("id")
        except SystemExit as err:
            last_err = err
    if last_err:
        raise last_err
    return None


def _resolve_comment(args):
    if getattr(args, "comment_file", ""):
        if not os.path.exists(args.comment_file):
            raise SystemExit(f"Comment file not found: {args.comment_file}")
        with open(args.comment_file, encoding="utf-8") as f:
            text = f.read().strip()
        if not text:
            raise SystemExit(f"Comment file is empty: {args.comment_file}")
        return text
    return (getattr(args, "comment", "") or "").replace("\\n", "\n").strip()


def cmd_setup(_args):
    print("=== Configuracion rapida de EarlyLoot Facebook ===")
    app_id = input("App ID [Enter para 1804630150610525]: ").strip() or "1804630150610525"
    app_secret = input("Pega tu App Secret (de Configuracion -> Basica): ").strip().strip('"')
    user_token = input("Pega tu User Access Token (del Explorador de API Graph): ").strip().strip('"')
    page_name = input("Nombre de tu pagina [Enter para EarlyLoot]: ").strip() or "EarlyLoot"
    ns = argparse.Namespace(
        app_id=app_id,
        app_secret=app_secret,
        user_token=user_token,
        page_name=page_name,
        page_id="",
    )
    cmd_exchange_token(ns)


def cmd_setup_template(_args):
    p = secrets_path()
    if os.path.exists(p):
        print(f"Secrets file already exists at: {p}")
        return
    save_secrets({
        "page_id": "PASTE_PAGE_ID_HERE",
        "page_access_token": "PASTE_PERMANENT_PAGE_TOKEN_HERE",
    })
    print(f"Created template at: {p}")


def cmd_exchange_token(args):
    # Step 1: Exchange short-lived user token -> long-lived user token (~60 days)
    q = urllib.parse.urlencode({
        "grant_type": "fb_exchange_token",
        "client_id": args.app_id,
        "client_secret": args.app_secret,
        "fb_exchange_token": args.user_token,
    })
    ex = _http_json(f"{GRAPH_BASE}/oauth/access_token?{q}")
    long_user_token = ex.get("access_token")
    if not long_user_token:
        raise SystemExit("Could not exchange user token.")

    # Step 2: Fetch Pages managed by this user -> returns permanent Page Access Tokens!
    q2 = urllib.parse.urlencode({
        "fields": "id,name,access_token,link",
        "access_token": long_user_token,
    })
    pages_res = _http_json(f"{GRAPH_BASE}/me/accounts?{q2}")
    pages = pages_res.get("data") or []
    if not pages:
        raise SystemExit("No Facebook Pages returned by /me/accounts. Check pages_show_list permission.")

    chosen = None
    if args.page_id:
        for pg in pages:
            if pg.get("id") == args.page_id:
                chosen = pg
                break
    elif args.page_name:
        needle = args.page_name.lower()
        for pg in pages:
            if needle in (pg.get("name") or "").lower():
                chosen = pg
                break
    if chosen is None:
        if len(pages) == 1:
            chosen = pages[0]
        else:
            names = ", ".join(f"{p.get('name')} (id={p.get('id')})" for p in pages)
            raise SystemExit(f"Multiple pages found ({names}). Re-run with --page-id or --page-name.")

    out_path = save_secrets({
        "page_id": chosen["id"],
        "page_name": chosen.get("name", ""),
        "page_link": chosen.get("link", ""),
        "page_access_token": chosen["access_token"],
    })
    print(f"Saved permanent Page Access Token for '{chosen.get('name')}' (ID: {chosen['id']}) -> {out_path}")


def cmd_verify(_args):
    sec = load_secrets()
    q = urllib.parse.urlencode({
        "fields": "id,name,link,fan_count,followers_count",
        "access_token": sec["page_access_token"],
    })
    info = _http_json(f"{GRAPH_BASE}/{sec['page_id']}?{q}")
    print("Facebook Page connection OK:")
    print(f"  Name:      {info.get('name')}")
    print(f"  ID:        {info.get('id')}")
    print(f"  URL:       {info.get('link', 'N/A')}")
    print(f"  Followers: {info.get('followers_count', info.get('fan_count', 'N/A'))}")


def _assert_no_url_in_caption(caption):
    import re
    if re.search(r"https?://\S+", caption, re.I):
        raise SystemExit(
            "BLOCKED: External URLs are forbidden in Facebook captions (strict link-in-first-comment rule). "
            "Remove the URL from --caption / --caption-file, end with 'Full story link in the first comment!', "
            "and pass the link via --comment-file preview/fb-comment.txt."
        )


def _resolve_caption(args):
    if getattr(args, "caption_file", ""):
        if not os.path.exists(args.caption_file):
            raise SystemExit(f"Caption file not found: {args.caption_file}")
        with open(args.caption_file, encoding="utf-8") as f:
            text = f.read().strip()
        if not text:
            raise SystemExit(f"Caption file is empty: {args.caption_file}")
        return text
    if not getattr(args, "caption", ""):
        raise SystemExit("Either --caption or --caption-file is required.")
    return args.caption.replace("\\n", "\n")


def cmd_check_url(args):
    import time
    deadline = time.time() + max(0, args.wait_seconds)
    attempt = 0
    while True:
        attempt += 1
        code = 0
        try:
            req = urllib.request.Request(
                args.url,
                method="GET",
                headers={"User-Agent": "EarlyLoot-Publisher/1.0"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                code = resp.getcode()
        except urllib.error.HTTPError as err:
            code = err.code
        except Exception as err:
            print(f"[attempt {attempt}] error checking {args.url}: {err}")
        print(f"{code} {args.url}", flush=True)
        if code == 200:
            return
        if time.time() >= deadline:
            raise SystemExit(f"URL did not return HTTP 200 (last status: {code}): {args.url}")
        time.sleep(max(5, args.interval))


def cmd_comment(args):
    sec = load_secrets()
    comment_text = _resolve_comment(args)
    if not comment_text:
        raise SystemExit("Either --comment or --comment-file is required.")
    cid = _post_comment(args.post_id, comment_text, sec["page_access_token"], page_id=sec["page_id"])
    print(f"Comment added! comment_id={cid}")


def cmd_delete(args):
    sec = load_secrets()
    q = urllib.parse.urlencode({"access_token": sec["page_access_token"]})
    res = _http_json(f"{GRAPH_BASE}/{args.post_id}?{q}", method="DELETE")
    print(f"Deleted! post_id={args.post_id} result={res}")


def cmd_edit(args):
    sec = load_secrets()
    caption = _resolve_caption(args)
    _assert_no_url_in_caption(caption)
    payload = urllib.parse.urlencode({
        "message": caption,
        "access_token": sec["page_access_token"],
    }).encode("utf-8")
    res = _http_json(f"{GRAPH_BASE}/{args.post_id}", method="POST", data=payload)
    print(f"Post updated! post_id={args.post_id} result={res}")


def cmd_status(_args):
    today = datetime.datetime.now(TZ_LOCAL).strftime("%Y-%m-%d")
    rows = []
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("date") == today:
                    rows.append(r)
    print(f"{len(rows)} Facebook post(s) logged for {today}:")
    for r in rows:
        print(f"  - [{r['time']}] {r['type']} | {r['slug']} | scheduled={r['scheduled_for']} | id={r['post_id']}")


def cmd_photo(args):
    if not os.path.exists(args.image):
        raise SystemExit(f"Image not found: {args.image}")
    sec = load_secrets()
    token = sec["page_access_token"]
    page_id = sec["page_id"]

    caption = _resolve_caption(args)
    _assert_no_url_in_caption(caption)
    comment_text = _resolve_comment(args)
    sched_ts = _parse_schedule_ts(args.schedule)
    if not sched_ts and not comment_text:
        raise SystemExit(
            "BLOCKED: Missing first comment (--comment-file preview/fb-comment.txt). "
            "Every immediate Facebook photo/Reel MUST include the article link in the first comment."
        )
    fields = {
        "caption": caption,
        "access_token": token,
    }
    if sched_ts:
        fields["published"] = "false"
        fields["scheduled_publish_time"] = str(sched_ts)
    else:
        fields["published"] = "true"

    body, ctype = _multipart_encode(fields, {"source": args.image})
    res = _http_json(
        f"{GRAPH_BASE}/{page_id}/photos",
        method="POST",
        data=body,
        headers={"Content-Type": ctype},
    )
    post_id = res.get("post_id") or res.get("id")
    print(f"Photo {'scheduled' if sched_ts else 'published'}! post_id={post_id}")

    if comment_text and not sched_ts and post_id:
        try:
            cid = _post_comment(post_id, comment_text, token, page_id=page_id)
            print(f"First comment added! comment_id={cid}")
        except SystemExit as e:
            print(f"Warning: Photo published, but first comment skipped ({e})")
    elif comment_text and sched_ts:
        print("Note: Meta API does not allow commenting on unpublished scheduled posts until they go live.")

    _append_log("photo", args.slug, post_id, args.schedule or "now", fields["caption"])


def cmd_reel(args):
    if not os.path.exists(args.video):
        raise SystemExit(f"Video not found: {args.video}")
    sec = load_secrets()
    token = sec["page_access_token"]
    page_id = sec["page_id"]
    file_size = os.path.getsize(args.video)

    # Phase 1: Start Reel upload session
    start_payload = urllib.parse.urlencode({
        "upload_phase": "start",
        "access_token": token,
    }).encode("utf-8")
    start_res = _http_json(f"{GRAPH_BASE}/{page_id}/video_reels", method="POST", data=start_payload)
    video_id = start_res.get("video_id")
    upload_url = start_res.get("upload_url") or f"{RUPLOAD_BASE}/{video_id}"
    if not video_id:
        raise SystemExit(f"Failed to start Reel upload: {start_res}")

    # Phase 2: Binary upload via curl (uses native TLS/HTTP2 matching Meta's Reels API docs; falls back to http.client)
    import shutil
    import subprocess
    curl_bin = shutil.which("curl.exe") or shutil.which("curl")
    if curl_bin:
        res_c = subprocess.run(
            [
                curl_bin, "-sS", "-X", "POST", upload_url,
                "-H", f"Authorization: OAuth {token}",
                "-H", "offset: 0",
                "-H", f"file_size: {file_size}",
                "-H", "Content-Type: application/octet-stream",
                "--data-binary", f"@{args.video}",
                "--max-time", "300",
                "-w", "\n%{http_code}",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if res_c.returncode != 0:
            raise SystemExit(f"Meta Reel upload failed (curl exit {res_c.returncode}): {res_c.stderr.strip()}")
        parts = res_c.stdout.rsplit("\n", 1)
        raw_up = parts[0].strip() if len(parts) == 2 else res_c.stdout.strip()
        status_code = int(parts[1].strip()) if len(parts) == 2 and parts[1].strip().isdigit() else 0
        if status_code >= 400 or (raw_up and '"success":false' in raw_up.replace(" ", "").lower()):
            raise SystemExit(f"Meta Reel upload error (HTTP {status_code}): {raw_up}")
    else:
        import http.client
        parsed = urllib.parse.urlsplit(upload_url)
        path_q = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        conn = http.client.HTTPSConnection(parsed.netloc, timeout=180)
        try:
            conn.putrequest("POST", path_q)
            conn.putheader("Authorization", f"OAuth {token}")
            conn.putheader("offset", "0")
            conn.putheader("file_size", str(file_size))
            conn.putheader("Content-Type", "application/octet-stream")
            conn.putheader("Content-Length", str(file_size))
            conn.endheaders()
            with open(args.video, "rb") as fh:
                while True:
                    chunk = fh.read(65536)
                    if not chunk:
                        break
                    conn.send(chunk)
            resp = conn.getresponse()
            raw_up = resp.read().decode("utf-8", errors="replace")
            if resp.status >= 400:
                raise SystemExit(f"Meta Reel upload error (HTTP {resp.status}): {raw_up}")
        finally:
            conn.close()

    # Phase 3: Finish & publish (or schedule)
    sched_ts = _parse_schedule_ts(args.schedule)
    caption = _resolve_caption(args)
    _assert_no_url_in_caption(caption)
    comment_text = _resolve_comment(args)
    if not sched_ts and not comment_text:
        raise SystemExit(
            "BLOCKED: Missing first comment (--comment-file preview/fb-comment.txt). "
            "Every immediate Facebook photo/Reel MUST include the article link in the first comment."
        )
    fin_fields = {
        "upload_phase": "finish",
        "video_id": video_id,
        "description": caption,
        "access_token": token,
    }
    if sched_ts:
        fin_fields["video_state"] = "SCHEDULED"
        fin_fields["scheduled_publish_time"] = str(sched_ts)
    else:
        fin_fields["video_state"] = "PUBLISHED"

    fin_payload = urllib.parse.urlencode(fin_fields).encode("utf-8")
    fin_res = _http_json(f"{GRAPH_BASE}/{page_id}/video_reels", method="POST", data=fin_payload)
    post_id = fin_res.get("post_id") or video_id
    print(f"Reel {'scheduled' if sched_ts else 'published'}! video_id={video_id} post_id={post_id}")

    if comment_text and not sched_ts and post_id:
        import time
        time.sleep(2)
        try:
            cid = _post_comment(post_id, comment_text, token, page_id=page_id, fallback_ids=[video_id])
            print(f"First comment added! comment_id={cid}")
        except SystemExit as e:
            print(f"Warning: Reel published, but first comment failed ({e})")

    _append_log("reel", args.slug, post_id, args.schedule or "now", fin_fields["description"])


def main():
    ap = argparse.ArgumentParser(description="EarlyLoot Facebook Page Publisher (Meta Graph API)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("setup", help="Interactive wizard to exchange and save permanent Page Access Token")
    sub.add_parser("setup-template", help="Create empty secrets template outside repo")

    p_ex = sub.add_parser("exchange-token", help="Convert short user token into permanent Page Access Token")
    p_ex.add_argument("--app-id", required=True)
    p_ex.add_argument("--app-secret", required=True)
    p_ex.add_argument("--user-token", required=True)
    p_ex.add_argument("--page-name", default="")
    p_ex.add_argument("--page-id", default="")

    sub.add_parser("verify", help="Verify Facebook Page API credentials")
    sub.add_parser("status", help="Show today's logged Facebook posts")

    p_cu = sub.add_parser("check-url", help="Check (or poll until) a URL returns HTTP 200")
    p_cu.add_argument("url")
    p_cu.add_argument("--wait-seconds", type=int, default=0, help="Max seconds to poll until HTTP 200")
    p_cu.add_argument("--interval", type=int, default=30, help="Seconds between polls")

    p_ph = sub.add_parser("photo", help="Publish or schedule a 16:9 photo post")
    p_ph.add_argument("--image", required=True)
    p_ph.add_argument("--caption", default="")
    p_ph.add_argument("--caption-file", default="")
    p_ph.add_argument("--comment", default="", help="Optional first comment (e.g. article link)")
    p_ph.add_argument("--comment-file", default="", help="File containing first comment text")
    p_ph.add_argument("--slug", default="")
    p_ph.add_argument("--schedule", default="", help='Optional UTC-5 time: "YYYY-MM-DD HH:MM"')

    p_rl = sub.add_parser("reel", help="Publish or schedule a 9:16 Reel")
    p_rl.add_argument("--video", required=True)
    p_rl.add_argument("--caption", default="")
    p_rl.add_argument("--caption-file", default="")
    p_rl.add_argument("--comment", default="", help="Optional first comment (e.g. article link)")
    p_rl.add_argument("--comment-file", default="", help="File containing first comment text")
    p_rl.add_argument("--slug", default="")
    p_rl.add_argument("--schedule", default="", help='Optional UTC-5 time: "YYYY-MM-DD HH:MM"')

    p_ed = sub.add_parser("edit", help="Update caption/message of an existing Facebook post")
    p_ed.add_argument("--post-id", required=True)
    p_ed.add_argument("--caption", default="")
    p_ed.add_argument("--caption-file", default="")

    p_cm = sub.add_parser("comment", help="Add a comment to an existing Facebook post or Reel")
    p_cm.add_argument("--post-id", required=True)
    p_cm.add_argument("--comment", default="")
    p_cm.add_argument("--comment-file", default="")

    p_dl = sub.add_parser("delete", help="Delete an existing Facebook post or Reel")
    p_dl.add_argument("--post-id", required=True)

    args = ap.parse_args()
    {
        "setup": cmd_setup,
        "setup-template": cmd_setup_template,
        "exchange-token": cmd_exchange_token,
        "verify": cmd_verify,
        "status": cmd_status,
        "check-url": cmd_check_url,
        "photo": cmd_photo,
        "reel": cmd_reel,
        "edit": cmd_edit,
        "comment": cmd_comment,
        "delete": cmd_delete,
    }[args.cmd](args)


if __name__ == "__main__":
    main()
