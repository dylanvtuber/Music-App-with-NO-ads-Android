import json, os, sys, threading, time, urllib.request
from urllib.parse import quote

_ready = threading.Event()
_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp"

def setup(files_dir):
    """Fetch the newest yt-dlp (a zipapp) at most every 12h so playback keeps working."""
    z = os.path.join(files_dir, "yt-dlp.zip")
    try:
        if not os.path.exists(z) or time.time() - os.path.getmtime(z) > 43200:
            with urllib.request.urlopen(_URL, timeout=25) as r, open(z + ".tmp", "wb") as f:
                f.write(r.read())
            os.replace(z + ".tmp", z)
    except Exception:
        pass
    if os.path.exists(z):
        sys.path.insert(0, z)
        try:
            import yt_dlp  # noqa
        except Exception:
            sys.path.remove(z); sys.modules.pop("yt_dlp", None)
            try: os.remove(z)
            except Exception: pass
    _ready.set()

def _y():
    _ready.wait(40)
    import yt_dlp
    return yt_dlp

def _opts(**k):
    return {"quiet": True, "no_warnings": True, "skip_download": True, **k}

def _artist(e):
    a = e.get("channel") or e.get("uploader") or ""
    t = e.get("title") or ""
    if not a and " - " in t:
        a = t.split(" - ")[0]
    return a.replace(" - Topic", "")

def _map(j):
    out = []
    for e in (j.get("entries") or [j]):
        if not e or not e.get("id"):
            continue
        out.append({"id": e["id"], "title": e.get("title") or "Untitled", "cid": e.get("channel_id") or "",
                    "artist": _artist(e),
                    "dur": e.get("duration") or 0})
    return out

def _list(url, n):
    with _y().YoutubeDL(_opts(extract_flat=True, playlistend=n)) as d:
        return d.extract_info(url, download=False)

def _music(q, n=25):
    try:  # YouTube Music, songs only
        t = _map(_list("https://music.youtube.com/search?q=" + quote(q) + "&sp=EgWKAQIIAWoKEAkQBRAKEAMQBA%3D%3D", n))
        if t:
            return t
    except Exception:
        pass
    return _map(_list("ytsearch%d:%s" % (n, q), n))

def search(q):
    if q.startswith("http"):
        j = _list(q, 200)
        return json.dumps({"isUrl": True, "title": j.get("title") or "Playlist", "tracks": _map(j)})
    return json.dumps({"isUrl": False, "tracks": _music(q)})

def artist(name, cid):
    t = []
    if cid:
        try:
            t = _map(_list("https://www.youtube.com/channel/%s/videos" % cid, 50))
        except Exception:
            pass
    return json.dumps({"tracks": t or _music(name, 40)})

def resolve(vid):
    with _y().YoutubeDL(_opts(format="bestaudio[ext=m4a]/bestaudio/best", noplaylist=True)) as d:
        return json.dumps(d.extract_info("https://www.youtube.com/watch?v=" + vid, download=False)["url"])

def lyrics(track, artist):
    try:
        from urllib.parse import urlencode
        p = {"track_name": track}
        if artist:
            p["artist_name"] = artist
        req = urllib.request.Request("https://lrclib.net/api/search?" + urlencode(p), headers={"User-Agent": "Tempo/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            j = json.loads(r.read().decode())
        hit = next((x for x in j if x.get("syncedLyrics")), None) or next((x for x in j if x.get("plainLyrics")), None)
        return json.dumps({"synced": hit.get("syncedLyrics") or "", "plain": hit.get("plainLyrics") or ""} if hit else None)
    except Exception:
        return json.dumps(None)

def _isp(e):
    import re
    return bool(re.search(r"list=", e.get("url") or "")) or bool(re.match(r"^(PL|OLAK|RDCLAK|FL)", e.get("id") or ""))

def _grab(u, name):
    try:
        j = _list(u, 30)
        out = []
        for e in (j.get("entries") or []):
            if not e or not e.get("id") or not _isp(e):
                continue
            hay = ((e.get("channel") or "") + " " + (e.get("uploader") or "") + " " + (e.get("title") or "")).lower()
            if name and name.lower() not in hay:
                continue
            u2 = e.get("url") or ""
            th = e.get("thumbnails") or []
            out.append({"id": e["id"], "title": e.get("title") or "Playlist",
                        "url": u2 if u2.startswith("http") else "https://www.youtube.com/playlist?list=" + e["id"],
                        "thumb": th[-1].get("url", "") if th else ""})
        return out
    except Exception:
        return []

def playlists(name, cid):
    out = _grab("https://www.youtube.com/channel/%s/playlists" % cid, "") if cid else []
    if len(out) < 4:
        out += _grab("https://www.youtube.com/results?search_query=" + quote(name) + "&sp=EgIQAw%253D%253D", name)
    seen, res = set(), []
    for p in out:
        if p["id"] not in seen:
            seen.add(p["id"]); res.append(p)
    return json.dumps(res[:24])
