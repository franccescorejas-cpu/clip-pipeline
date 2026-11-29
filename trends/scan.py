# Trend scanner: finds breakout YouTube Shorts in our niches and ranks them by views-per-hour.
# Auth: the API key is injected by the environment's network secret (header X-Goog-Api-Key),
# or read from env YT_API_KEY for local runs. Never commit a key.
# usage: python3 scan.py out.json [days=7]
import os, sys, json, math, datetime as dt, urllib.request, urllib.parse
API = "https://www.googleapis.com/youtube/v3/"
KEY = os.environ.get("YT_API_KEY", "")
NICHES = {
  "brain & body science": ["what happens to your body", "what caffeine does to your brain", "your brain on", "science shorts body"],
  "what if": ["what if the moon disappeared", "what if science", "what would happen if"],
  "scary science / rules horror": ["rules horror story", "night shift rules", "deep sea horror", "scary science facts"],
  "space & ocean": ["deep sea creatures", "space facts shorts", "black hole explained"],
}
def get(ep, **p):
    if KEY: p["key"] = KEY
    req = urllib.request.Request(API + ep + "?" + urllib.parse.urlencode(p), headers={"User-Agent": "trend-scanner"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
def iso_dur(s):
    import re; m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or ""); h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0); return h * 3600 + mi * 60 + se
def scan(days=7):
    after = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"); now = dt.datetime.utcnow(); rows = {}
    for niche, qs in NICHES.items():
        for q in qs:
            ids = [i["id"]["videoId"] for i in get("search", part="id", q=q, type="video", videoDuration="short", order="viewCount", publishedAfter=after, maxResults=25).get("items", [])]
            if not ids: continue
            for v in get("videos", part="snippet,statistics,contentDetails", id=",".join(ids)).get("items", []):
                d = iso_dur(v["contentDetails"].get("duration"));
                if d > 180: continue
                pub = dt.datetime.strptime(v["snippet"]["publishedAt"], "%Y-%m-%dT%H:%M:%SZ"); hrs = max(1, (now - pub).total_seconds() / 3600)
                s = v["statistics"]; views = int(s.get("viewCount", 0)); likes = int(s.get("likeCount", 0)); com = int(s.get("commentCount", 0))
                rows[v["id"]] = dict(id=v["id"], niche=niche, query=q, title=v["snippet"]["title"], channel=v["snippet"]["channelTitle"], channel_id=v["snippet"]["channelId"],
                    published=v["snippet"]["publishedAt"], seconds=d, views=views, likes=likes, comments=com, hours=round(hrs, 1), vph=round(views / hrs),
                    like_rate=round(likes / max(views, 1) * 100, 2), comment_rate=round(com / max(views, 1) * 1000, 2), url=f"https://youtube.com/shorts/{v['id']}")
    # channel size, to spot small channels that broke out
    cids = list({r["channel_id"] for r in rows.values()})
    subs = {}
    for i in range(0, len(cids), 50):
        for c in get("channels", part="statistics", id=",".join(cids[i:i + 50])).get("items", []): subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0) or 0)
    for r in rows.values(): r["subs"] = subs.get(r["channel_id"], 0); r["outlier"] = round(r["views"] / max(r["subs"], 1000), 1)
    return sorted(rows.values(), key=lambda r: -r["vph"])
if __name__ == "__main__":
    out = scan(int(sys.argv[2]) if len(sys.argv) > 2 else 7); json.dump(out, open(sys.argv[1], "w"), indent=1)
    print(len(out), "shorts"); [print(f'{r["vph"]:>8} v/h  {r["views"]:>9}  {r["subs"]:>8} subs  {r["title"][:60]}') for r in out[:15]]
