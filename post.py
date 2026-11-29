#!/usr/bin/env python3
"""curtain_hino 自動投稿スクリプト（Instagram API with Instagram Login）
使い方:
  python3 post.py --date 2026-12-01            # 公開する
  python3 post.py --date 2026-12-01 --dry-run  # コンテナ作成まで（公開しない）
トークン: 環境変数 IG_ACCESS_TOKEN、無ければネットワークシークレットで付く Authorization ヘッダーを使う。
"""
import argparse, json, os, sys, time, urllib.request, urllib.parse, datetime

API = "https://graph.instagram.com/v27.0"
RAW = "https://raw.githubusercontent.com/edito-imotani/hino-ig-media/main"
HERE = os.path.dirname(os.path.abspath(__file__))

def call(method, path, params=None):
    params = dict(params or {})
    headers = {}
    tok = os.environ.get("IG_ACCESS_TOKEN")
    if tok:
        headers["Authorization"] = "Bearer " + tok
    url = path if path.startswith("http") else API + path
    data = None
    if method == "GET":
        if params:
            url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        raise SystemExit(f"API error {e.code} {path}: {body}")

def wait_ready(cid, tries=30, sleep=10):
    for _ in range(tries):
        st = call("GET", f"/{cid}", {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            return st
        if code in ("ERROR", "EXPIRED"):
            raise SystemExit(f"container {cid} {code}: {st}")
        time.sleep(sleep)
    raise SystemExit(f"container {cid} timeout")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    qf = os.path.join(HERE, "queue", a.date + ".json")
    pf = os.path.join(HERE, "posted", a.date + ".json")
    if not os.path.exists(qf):
        print(f"NO_POST: {a.date} の投稿予定はありません"); return
    if os.path.exists(pf) and not a.dry_run:
        print(f"ALREADY_POSTED: {open(pf).read()}"); return
    q = json.load(open(qf))
    if q.get("skip"):
        print(f"SKIP: {q.get('skip')}"); return
    me = call("GET", "/me", {"fields": "user_id,username"})
    uid = me.get("user_id") or me.get("id")
    print("account:", me.get("username"), uid)
    base = f"{RAW}/media/{a.date}"
    if q["type"] == "REELS":
        p = {"media_type": "REELS", "video_url": f"{base}/{q['video']}", "caption": q["caption"]}
        if q.get("cover"):
            p["cover_url"] = f"{base}/{q['cover']}"
        cid = call("POST", f"/{uid}/media", p)["id"]
        wait_ready(cid, tries=30, sleep=20)
    elif q["type"] == "IMAGE":
        cid = call("POST", f"/{uid}/media", {"image_url": f"{base}/{q['images'][0]}", "caption": q["caption"]})["id"]
        wait_ready(cid)
    else:
        kids = []
        for img in q["images"]:
            k = call("POST", f"/{uid}/media", {"image_url": f"{base}/{img}", "is_carousel_item": "true"})["id"]
            wait_ready(k)
            kids.append(k)
        cid = call("POST", f"/{uid}/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": q["caption"]})["id"]
        wait_ready(cid)
    print("container ready:", cid)
    if a.dry_run:
        print("DRY_RUN_OK: 公開はしていません"); return
    mid = call("POST", f"/{uid}/media_publish", {"creation_id": cid})["id"]
    info = call("GET", f"/{mid}", {"fields": "permalink,timestamp"})
    rec = {"date": a.date, "media_id": mid, "permalink": info.get("permalink"), "published_at": info.get("timestamp")}
    os.makedirs(os.path.dirname(pf), exist_ok=True)
    json.dump(rec, open(pf, "w"), ensure_ascii=False, indent=2)
    print("PUBLISHED:", json.dumps(rec, ensure_ascii=False))

if __name__ == "__main__":
    main()
