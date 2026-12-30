#!/usr/bin/env python3
"""Instagram API (Instagram Login) で リール / ストーリーズ / 画像投稿 を公開する。

使い方:
  python scripts/ig_publish.py --kind reels   --url <公開mp4のURL> --caption-file caption.txt
  python scripts/ig_publish.py --kind stories --url <公開mp4/jpgのURL>
  python scripts/ig_publish.py --queue posts/queue.json   # 予約キューの期限到来分を投稿

環境変数: IG_ACCESS_TOKEN（必須）
"""
import argparse, datetime as dt, json, os, sys, time, urllib.parse, urllib.request

TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
# EAA… はFacebook系（統合ログイン/システムユーザー）トークン、IGAA… はInstagramログインのトークン
API = "https://graph.instagram.com/v23.0" if TOKEN.startswith("IG") else "https://graph.facebook.com/v23.0"
IG_USER_ID = os.environ.get("IG_USER_ID", "17841464368555198")
JST = dt.timezone(dt.timedelta(hours=9))
RAW_BASE = "https://raw.githubusercontent.com/udonmania/udonmania-assets/main/"


def call(method, path, params=None):
    params = dict(params or {})
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"API error {e.code}: {e.read().decode()}")


def ig_user_id():
    if "graph.instagram.com" in API:
        return call("GET", "me", {"fields": "user_id,username"})
    r = call("GET", IG_USER_ID, {"fields": "id,username"})
    return {"user_id": r["id"], "username": r.get("username")}


def publish(kind, url, caption="", ai_generated=True):
    me = ig_user_id()
    uid, name = me["user_id"], me.get("username")
    if name and name != "kyukanbi_shiranai":
        raise SystemExit(f"想定外のアカウントです: {name}")
    is_video = url.lower().split("?")[0].endswith((".mp4", ".mov"))
    p = {}
    if kind == "reels":
        p.update(media_type="REELS", video_url=url, caption=caption, share_to_feed="true")
    elif kind == "stories":
        p.update(media_type="STORIES")
        p["video_url" if is_video else "image_url"] = url
    elif kind == "image":
        p.update(image_url=url, caption=caption)
    else:
        raise SystemExit("kind は reels / stories / image")
    if ai_generated and is_video:
        p["is_ai_generated"] = "true"
    c = call("POST", f"{uid}/media", p)
    cid = c["id"]
    print("container", cid)
    for _ in range(60):  # 最大10分
        st = call("GET", cid, {"fields": "status_code,status"})
        print("status", st.get("status_code"))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise SystemExit(f"処理失敗: {st}")
        time.sleep(10)
    res = call("POST", f"{uid}/media_publish", {"creation_id": cid})
    print("published", res)
    return res["id"]


def resolve(u):
    return u if u.startswith("http") else RAW_BASE + u.lstrip("/")


def run_queue(path):
    q = json.load(open(path, encoding="utf-8"))
    now = dt.datetime.now(JST)
    changed = False
    for item in q:
        if item.get("done"):
            continue
        when = dt.datetime.fromisoformat(item["when"])
        if when.tzinfo is None:
            when = when.replace(tzinfo=JST)
        if when > now:
            continue
        cap = item.get("caption", "")
        if item.get("caption_file"):
            cap = open(item["caption_file"], encoding="utf-8").read().strip()
        mid = publish(item["kind"], resolve(item["url"]), cap, item.get("ai_generated", True))
        item["done"] = now.isoformat(timespec="minutes")
        item["media_id"] = mid
        changed = True
    if changed:
        json.dump(q, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(path, "a").write("\n")
    print("changed" if changed else "nothing due")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind")
    ap.add_argument("--url")
    ap.add_argument("--caption-file")
    ap.add_argument("--no-ai-label", action="store_true")
    ap.add_argument("--queue")
    ap.add_argument("--whoami", action="store_true")
    a = ap.parse_args()
    if not TOKEN:
        raise SystemExit("IG_ACCESS_TOKEN が未設定です")
    if a.whoami:
        print(ig_user_id())
    elif a.queue:
        run_queue(a.queue)
    else:
        cap = open(a.caption_file, encoding="utf-8").read().strip() if a.caption_file else ""
        publish(a.kind, resolve(a.url), cap, not a.no_ai_label)
