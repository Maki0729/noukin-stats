import json, os, sys, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

HANDLES = ["kyouno_noukin", "mofurica"]  # チャンネルを増やすときはここに足す
KEY = os.environ.get("YT_API_KEY", "")
API = "https://www.googleapis.com/youtube/v3/"


def get(path, **params):
    params["key"] = KEY
    url = API + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit("YouTube API error: HTTP %s (%s)" % (e.code, path))


def num(d, k):
    v = d.get(k)
    return int(v) if v is not None else None


def collect(handle):
    ch = get("channels", part="statistics,contentDetails", forHandle=handle)
    items = ch.get("items") or []
    if not items:
        sys.exit("channel not found: " + handle)
    st = items[0]["statistics"]
    out = {"handle": handle, "subs": num(st, "subscriberCount"),
           "views": num(st, "viewCount"), "videos": num(st, "videoCount"), "list": []}
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl = get("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50) if out["videos"] else {}
    ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    if ids:
        vs = get("videos", part="statistics,snippet", id=",".join(ids))
        for v in vs.get("items", []):
            s = v["statistics"]
            out["list"].append({"id": v["id"], "title": v["snippet"]["title"],
                                "publishedAt": v["snippet"]["publishedAt"],
                                "views": num(s, "viewCount"), "likes": num(s, "likeCount"),
                                "comments": num(s, "commentCount")})
    return out


def main():
    if not KEY:
        sys.exit("YT_API_KEY is empty")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.makedirs("data", exist_ok=True)
    for h in HANDLES:
        d = collect(h)
        d["at"] = now
        with open("data/%s_latest.json" % h, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        hp = "data/%s_history.json" % h
        hist = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else []
        hist.append({"t": now, "subs": d["subs"], "views": d["views"], "videos": d["videos"]})
        with open(hp, "w", encoding="utf-8") as f:
            json.dump(hist[-3000:], f)
        print(h, "ok", d["subs"], d["views"], d["videos"])


if __name__ == "__main__":
    main()
