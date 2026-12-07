import os
import re
import time
import requests

CLIENT_ID = os.getenv("BLOGGER_CLIENT_ID")
CLIENT_SECRET = os.getenv("BLOGGER_CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("BLOGGER_REFRESH_TOKEN")

MOVIE_BLOG_ID = os.getenv("BLOGGER_BLOG_ID")
SCIENCE_BLOG_ID = os.getenv("SCIENCE_BLOG_ID", "7458950930937100232")
NASA_API_KEY = os.getenv("NASA_API_KEY", "DEMO_KEY")

POST_MODE = os.getenv("POST_MODE", "movies").strip().lower()
POSTS_PER_RUN = 50

# TMDB Multi-Key Rotation
TMDB_KEYS = [
    "ea220cf0b8ca48bb8aa393a5228b688b",
    "34ec842764ccb43044ef60aedd440182",
    "4e44d9029b1270a757cddc766a1bcb63"
]
env_tmdb = os.getenv("TMDB_API_KEY")
if env_tmdb and env_tmdb not in TMDB_KEYS:
    TMDB_KEYS.insert(0, env_tmdb)

MOVIE_POSTED_FILE = "posted_movies.txt"
SCIENCE_POSTED_FILE = "posted_nasa.txt"

DEFAULT_MOVIE_IMAGE = "https://picsum.photos/1200/700"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w1280"
DEFAULT_NASA_IMAGE = "https://images-assets.nasa.gov/image/PIA12348/PIA12348~medium.jpg"

# Official App Links & Platforms (Movie Blog Only)
FILM_BOX_TV_LINK = "https://drive.google.com/file/d/15YuI39ccXY4lznuBBGoi5NS_hPfBcvPQ/view?usp=sharing"
FILM_BOX_LINK = "https://drive.google.com/file/d/1eNO6ClWqPI0ePXBOdURvJ8j4WHaPb9TN/view?usp=sharing"
SHELF_SORT_LINK = "https://drive.google.com/file/d/1nM02IkAQLLxzpiWlxg-qqOFhQrFsbIrq/view?usp=sharing"
MEGA_MART_SORT_LINK = "https://drive.google.com/file/d/1kGV2DVJi9TqSXQ6TaficLgYUXZGTUh1i/view?usp=drive_link"
WORLD_SCRIPTURES_LINK = "https://drive.google.com/file/d/1inBpnvbO881w94TNaZvKNwCCuVQseMu_/view?usp=drive_link"
WOODSLIDE_LINK = "https://drive.google.com/file/d/1hAD42WUxKGa-JFKp7xVw95GiL3m5oNDw/view?usp=sharing"
WATCH_EARN_LINK = "https://drive.google.com/file/d/1n1WEie2E5qVi9KOdcI-KBUq44JuS2IIs/view?usp=sharing"
WHATSAPP_LINK = "https://chat.whatsapp.com/L02vNHjowvW83MLbJVqIwC?s=cl&p=a&mlu=4&ilr=4"
WHATSAPP_CHANNEL_LINK = "https://whatsapp.com/channel/0029Vb9dDgtBPzjYQWsyKg0u"
FB_PAGE_LINK = "https://www.facebook.com/profile.php?id=61595278122419"
FB_GROUP_LINK = "https://www.facebook.com/share/g/19zsQAbGu7/"
INSTAGRAM_LINK = "https://www.instagram.com/filmboxseries?exln=cTF0dnRlZXV0MXhm"
BLOGGER_LINK = "https://filmboxproductions.blogspot.com"
PAYPAL_LINK = "https://www.paypal.com/donate?business=lomalianorman@gmail.com&currency_code=USD"

SPACE_TOPICS = [
    "James Webb Space Telescope",
    "Hubble Deep Field",
    "Mars Perseverance Rover",
    "Black Hole",
    "Supernova Remnant",
    "Saturn Rings",
    "Artemis Moon Mission",
    "International Space Station",
    "Solar Flare",
    "Exoplanet",
    "Nebula",
    "Jupiter Juno",
    "Asteroid Belt",
    "Cosmic Microwave Background",
    "Galactic Core"
]


def get_access_token():
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "grant_type": "refresh_token"
        },
        timeout=30
    )
    response.raise_for_status()
    return response.json()["access_token"]


def normalize_title(title):
    cleaned = re.sub(r"\s*\|\s*Science\s*&\s*Space.*$", "", str(title or ""), flags=re.IGNORECASE)
    cleaned = re.sub(r"\(\d{4}\)", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def load_posted_entries(history_file):
    posted_ids = set()
    posted_titles = set()
    if not os.path.exists(history_file):
        return posted_ids, posted_titles
    with open(history_file, "r", encoding="utf-8") as f:
        for line in f:
            raw = line.strip()
            if not raw:
                continue
            if raw.startswith("TITLE::"):
                posted_titles.add(raw[7:].strip().lower())
            else:
                posted_ids.add(raw)
    return posted_ids, posted_titles


def mark_posted(item_id, history_file, title=""):
    if not item_id:
        return
    with open(history_file, "a", encoding="utf-8") as f:
        f.write(str(item_id).strip() + "\n")
        norm = normalize_title(title)
        if norm:
            f.write(f"TITLE::{norm}\n")


def publish_post(blog_id, token, title, content, labels=None):
    url = f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/"
    headers = {"Authorization": f"Bearer {token}"}
    body = {"title": title, "content": content}
    if labels:
        body["labels"] = labels

    for attempt in range(1, 4):
        response = requests.post(url, headers=headers, json=body, timeout=30)

        if response.ok:
            return "SUCCESS"

        if response.status_code == 429:
            wait_time = 20 * attempt
            print(f"Rate limited (429) on '{title}'. Waiting {wait_time}s (attempt {attempt}/3)...")
            time.sleep(wait_time)
            continue

        if response.status_code == 403 and "Limit" in response.text:
            print("Blogger daily publishing quota reached for today.")
            return "QUOTA_EXCEEDED"

        print(f"Failed to post '{title}': {response.text}")
        return "ERROR"

    print(f"Skipping '{title}' after repeated 429 rate limits.")
    return "RATE_LIMITED"


# -------------------- MOVIE LOGIC --------------------

def make_tmdb_request(endpoint, params=None):
    if params is None:
        params = {}
    for key in TMDB_KEYS:
        params["api_key"] = key
        url = f"https://api.themoviedb.org/3/{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            if response.status_code == 429:
                print("TMDB Key rate limited. Rotating key...")
                continue
        except Exception as e:
            print(f"TMDB Request Error: {e}")
            continue
    return {}


def fetch_movies(target_count=50, seen_ids=None):
    seen_ids = seen_ids or set()
    movies = []
    endpoints = [
        ("trending/movie/day", {}),
        ("movie/popular", {}),
        ("movie/top_rated", {}),
        ("discover/movie", {"sort_by": "popularity.desc"})
    ]
    for endpoint, base_params in endpoints:
        for page in range(1, 15):
            if len(movies) >= target_count + 25:
                return movies
            params = dict(base_params)
            params["page"] = page
            data = make_tmdb_request(endpoint, params)
            results = data.get("results", [])
            if not results:
                break
            for item in results:
                movie_id = item.get("id")
                if not movie_id:
                    continue
                str_id = str(movie_id)
                if str_id in seen_ids or any(str(m["id"]) == str_id for m in movies):
                    continue
                details = make_tmdb_request(f"movie/{movie_id}")
                title = item.get("title") or item.get("original_title", "Unknown Title")
                overview = item.get("overview") or details.get("overview") or "No overview available for this cinematic release."
                release_date = item.get("release_date") or details.get("release_date") or "Coming Soon"
                vote_average = item.get("vote_average", 0)
                vote_count = details.get("vote_count", item.get("vote_count", 0))
                tagline = details.get("tagline", "")
                runtime = details.get("runtime", 0)
                budget = details.get("budget", 0)
                revenue = details.get("revenue", 0)
                status = details.get("status", "Released")
                genres_list = details.get("genres", [])
                genres_str = ", ".join([g.get("name", "") for g in genres_list]) if genres_list else "Cinematic, Drama, Action"
                production_companies = details.get("production_companies", [])
                companies_str = ", ".join([c.get("name", "") for c in production_companies[:3]]) if production_companies else "Independent Studios"
                poster_path = item.get("poster_path") or details.get("poster_path")
                image_url = f"{TMDB_IMAGE_BASE}{poster_path}" if poster_path else DEFAULT_MOVIE_IMAGE
                movies.append({
                    "id": movie_id,
                    "title": title,
                    "overview": overview,
                    "release_date": release_date,
                    "vote_average": vote_average,
                    "vote_count": vote_count,
                    "tagline": tagline,
                    "runtime": runtime,
                    "budget": budget,
                    "revenue": revenue,
                    "status": status,
                    "genres": genres_str,
                    "companies": companies_str,
                    "image_url": image_url
                })
                if len(movies) >= target_count + 25:
                    return movies
    return movies


def format_movie_content(movie):
    title = movie["title"]
    overview = movie["overview"]
    release_date = movie["release_date"]
    vote_average = movie["vote_average"]
    vote_count = movie["vote_count"]
    tagline = movie["tagline"]
    runtime = movie["runtime"]
    budget = movie["budget"]
    revenue = movie["revenue"]
    status = movie["status"]
    genres = movie["genres"]
    companies = movie["companies"]
    image_url = movie["image_url"]
    movie_id = movie["id"]
    stream_url = f"https://vidlink.pro/movie/{movie_id}?autoplay=true"
    runtime_display = f"{runtime} mins" if runtime else "Standard Feature"
    budget_display = f"${budget:,}" if budget and budget > 0 else "N/A"
    revenue_display = f"${revenue:,}" if revenue and revenue > 0 else "N/A"

    return f"""
<div style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width:900px; margin:auto; line-height:1.8; color:#cbd5e1; background: radial-gradient(circle at top left, #1e1b4b 0%, #0f172a 50%, #020617 100%); padding:30px; border-radius:20px; border: 2px solid rgba(56, 189, 248, 0.4); box-shadow: 0 20px 50px rgba(0,0,0,0.8);">
<h1 style="font-size:34px; font-weight:900; text-align:center; margin-bottom:10px; text-transform:uppercase; letter-spacing:1px; background:linear-gradient(90deg, #38bdf8, #25d366, #f472b6, #fbbf24); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">{title}</h1>
{f'<p style="text-align:center; font-style:italic; color:#38bdf8; font-size:16px; margin-bottom:20px; font-weight:600;">"{tagline}"</p>' if tagline else ''}
<img src="{image_url}" alt="{title}" style="max-width: 100%; height: auto; border-radius: 14px; margin-bottom: 25px; display: block; margin-left:auto; margin-right:auto; box-shadow: 0 12px 35px rgba(0,0,0,0.8); border: 2px solid rgba(56, 189, 248, 0.3);" />
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 25px;">
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #38bdf8; font-size: 14px; color:#cbd5e1;">📅 <strong>Release Date:</strong><br><span style="color:#f8fafc; font-weight:600;">{release_date}</span></div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #fbbf24; font-size: 14px; color:#cbd5e1;">⭐ <strong>TMDB Score:</strong><br><span style="color:#fbbf24; font-weight:bold;">{vote_average} / 10</span> <span style="font-size:11px; color:#94a3b8;">({vote_count} votes)</span></div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #25d366; font-size: 14px; color:#cbd5e1;">⏱️ <strong>Runtime:</strong><br><span style="color:#f8fafc; font-weight:600;">{runtime_display}</span></div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #f472b6; font-size: 14px; color:#cbd5e1;">🎬 <strong>Genres:</strong><br><span style="color:#f8fafc; font-weight:600;">{genres}</span></div>
</div>
<h2 style="color:#38bdf8; border-bottom:2px solid rgba(56,189,248,0.3); padding-bottom:8px; text-transform:uppercase; font-size:20px; margin-top:25px;">📖 Comprehensive Story Overview</h2>
<p style="font-size:16px; color:#e2e8f0; font-weight:500; line-height:1.7; background: rgba(15, 23, 42, 0.5); padding: 18px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">{overview}</p>
<h2 style="color:#fbbf24; border-bottom:2px solid rgba(251,191,36,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">📊 Movie Specifications &amp; Production</h2>
<div style="background: rgba(15, 23, 42, 0.85); padding: 18px; border-radius: 12px; font-size: 14.5px; color:#cbd5e1; line-height: 1.6; border: 1px solid rgba(255,255,255,0.05);">
  <ul style="margin: 0; padding-left: 20px;">
    <li><strong>Production Status:</strong> <span style="color:#f8fafc;">{status}</span></li>
    <li><strong>Production Companies:</strong> <span style="color:#f8fafc;">{companies}</span></li>
    <li><strong>Production Budget:</strong> <span style="color:#f8fafc;">{budget_display}</span></li>
    <li><strong>Box Office Revenue:</strong> <span style="color:#f8fafc;">{revenue_display}</span></li>
  </ul>
</div>
<h2 style="color:#f472b6; border-bottom:2px solid rgba(244,114,182,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">🍿 Watch / Stream Online in HD</h2>
<div id="filmbox-player-container" style="position: relative; width: 100%; height: 0; padding-bottom: 56.25%; margin-bottom: 35px; box-shadow:0 12px 35px rgba(0,0,0,0.9); border-radius:14px; overflow:hidden; border: 2px solid rgba(244,114,182,0.4);">
  <iframe id="filmbox-video-frame" src="{stream_url}" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" allow="autoplay; encrypted-media; fullscreen; picture-in-picture; web-share" allowfullscreen="true"></iframe>
  <div id="filmbox-paywall-modal" style="display:none; position:absolute; top:0; left:0; width:100%; height:100%; background:rgba(2, 6, 23, 0.95); z-index:9999; padding:20px; box-sizing:border-box; overflow-y:auto; text-align:center;">
    <div style="max-width:600px; margin:20px auto; background:linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); border:2px solid #38bdf8; border-radius:20px; padding:25px;">
      <span style="background:rgba(56,189,248,0.2); color:#38bdf8; padding:5px 15px; border-radius:20px; font-size:11px; font-weight:800; text-transform:uppercase; border:1px solid #38bdf8;">⏳ Free 10-Minute Trial Ended</span>
      <h2 style="color:#ffffff; font-size:24px; margin:15px 0 10px 0; text-transform:uppercase;">Unlock Unlimited HD Streaming</h2>
      <div style="display:flex; flex-direction:column; gap:10px; max-height:300px; overflow-y:auto;">
        <a href="https://www.paypal.com/ncp/payment/GGNT396SFSNCC" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #a855f7; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#e879f9; font-weight:800; font-size:14px;">✨ Trial VIP Pass</span><span style="background:#a855f7; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.10 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/NUZ4E4JMHTB92" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #38bdf8; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#38bdf8; font-weight:800; font-size:14px;">🔥 Daily VIP Pass</span><span style="background:#38bdf8; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.40 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/LMANQFKU3MMNS" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #22c55e; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#4ade80; font-weight:800; font-size:14px;">⚡ Weekend VIP Pass</span><span style="background:#22c55e; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.90 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/K8PHR3W33B83A" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #eab308; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#facc15; font-weight:800; font-size:14px;">👑 Weekly Master VIP</span><span style="background:#eab308; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$1.90 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/6JY7ZUPLGM78U" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #ec4899; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#f472b6; font-weight:800; font-size:14px;">💎 Monthly VIP Pass</span><span style="background:#ec4899; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$5.80 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/V3V43NQ97MAWC" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #06b6d4; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#22d3ee; font-weight:800; font-size:14px;">🏆 Annual Diamond VIP</span><span style="background:#06b6d4; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$42.30 USD</span></a>
        <a href="https://www.paypal.com/ncp/payment/EDTSB5JV9CC8G" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #f97316; padding:12px 18px; border-radius:12px; text-decoration:none;"><span style="color:#fb923c; font-weight:800; font-size:14px;">🚀 Lifetime VIP Pass (Best Value)</span><span style="background:#f97316; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$76.90 USD</span></a>
      </div>
    </div>
  </div>
</div>
<div style="background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); padding: 35px 20px; border-radius: 20px; text-align: center; margin-top: 40px; border: 2px solid #38bdf8;">
  <h2 style="font-size: 26px; font-weight: 900; margin: 10px 0 25px 0; color: #38bdf8; text-transform: uppercase;">Install Our Official Apps</h2>
  <div style="display: flex; flex-direction: column; gap: 18px; text-align: left; max-width: 720px; margin: 0 auto;">
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #38bdf8;"><div style="color: #38bdf8; font-size: 18px; font-weight: 900;">📺 Film Box TV</div><a href="{FILM_BOX_TV_LINK}" target="_blank" rel="noopener noreferrer" style="color: #38bdf8;">Install Film Box TV</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #38bdf8;"><div style="color: #38bdf8; font-size: 18px; font-weight: 900;">🎬 Film Box</div><a href="{FILM_BOX_LINK}" target="_blank" rel="noopener noreferrer" style="color: #4ade80;">Install Film Box</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #a855f7;"><div style="color: #e879f9; font-size: 18px; font-weight: 900;">🎮 Shelf Sort</div><a href="{SHELF_SORT_LINK}" target="_blank" rel="noopener noreferrer" style="color: #e879f9;">Install Shelf Sort</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #10b981;"><div style="color: #34d399; font-size: 18px; font-weight: 900;">🛒 Mega Mart Sort</div><a href="{MEGA_MART_SORT_LINK}" target="_blank" rel="noopener noreferrer" style="color: #34d399;">Install Mega Mart Sort</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #fbbf24;"><div style="color: #fbbf24; font-size: 18px; font-weight: 900;">📖 World Scriptures</div><a href="{WORLD_SCRIPTURES_LINK}" target="_blank" rel="noopener noreferrer" style="color: #fbbf24;">Install World Scriptures</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #f472b6;"><div style="color: #f472b6; font-size: 18px; font-weight: 900;">🪵 Woodslide</div><a href="{WOODSLIDE_LINK}" target="_blank" rel="noopener noreferrer" style="color: #f472b6;">Install Woodslide</a></div>
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #06b6d4;"><div style="color: #22d3ee; font-size: 18px; font-weight: 900;">💰 Watch &amp; Earn</div><a href="{WATCH_EARN_LINK}" target="_blank" rel="noopener noreferrer" style="color: #22d3ee;">Install Watch &amp; Earn</a></div>
  </div>
</div>
<div style="background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); padding: 28px 20px; border-radius: 20px; text-align: center; margin-top: 30px; border: 2px solid rgba(56, 189, 248, 0.5);">
  <div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 12px;">
    <a href="{BLOGGER_LINK}" target="_blank" rel="noopener noreferrer" style="color: #38bdf8;">Blogger</a>
    <a href="{FB_PAGE_LINK}" target="_blank" rel="noopener noreferrer" style="color: #60a5fa;">Facebook Page</a>
    <a href="{FB_GROUP_LINK}" target="_blank" rel="noopener noreferrer" style="color: #38bdf8;">Facebook Group</a>
    <a href="{WHATSAPP_LINK}" target="_blank" rel="noopener noreferrer" style="color: #4ade80;">WhatsApp VIP</a>
    <a href="{WHATSAPP_CHANNEL_LINK}" target="_blank" rel="noopener noreferrer" style="color: #4ade80;">WhatsApp Channel</a>
    <a href="{INSTAGRAM_LINK}" target="_blank" rel="noopener noreferrer" style="color: #f43f5e;">Instagram</a>
    <a href="{PAYPAL_LINK}" target="_blank" rel="noopener noreferrer" style="color: #fbbf24;">PayPal</a>
  </div>
</div>
</div>
<script>
  document.addEventListener("DOMContentLoaded", function() {{
    const TRIAL_DURATION = 600000;
    const storageKey = "filmbox_trial_start_{movie_id}";
    let startTime = localStorage.getItem(storageKey);
    if (!startTime) {{
      startTime = Date.now();
      localStorage.setItem(storageKey, startTime);
    }}
    function checkTrialTime() {{
      let elapsed = Date.now() - parseInt(startTime, 10);
      if (elapsed >= TRIAL_DURATION) {{
        document.getElementById("filmbox-paywall-modal").style.display = "block";
        document.getElementById("filmbox-video-frame").src = "";
      }} else {{
        setTimeout(checkTrialTime, 5000);
      }}
    }}
    checkTrialTime();
  }});
</script>
"""


def run_movies(token):
    seen_ids, _ = load_posted_entries(MOVIE_POSTED_FILE)
    movies = fetch_movies(target_count=POSTS_PER_RUN, seen_ids=seen_ids)
    posted_count = 0
    for movie in movies:
        if posted_count >= POSTS_PER_RUN:
            break
        str_id = str(movie["id"])
        if str_id in seen_ids:
            continue
        year = movie["release_date"][:4] if movie["release_date"] and len(movie["release_date"]) >= 4 else "2026"
        title = f"Watch {movie['title']} ({year}) Full Movie Online"
        status = publish_post(MOVIE_BLOG_ID, token, title, format_movie_content(movie))
        if status == "SUCCESS":
            mark_posted(str_id, MOVIE_POSTED_FILE)
            seen_ids.add(str_id)
            posted_count += 1
            print(f"Posted Movie: {movie['title']}")
            time.sleep(3)
        elif status == "QUOTA_EXCEEDED":
            break
    print(f"Finished Movies! Posted {posted_count} movies.")


# -------------------- SCIENCE & SPACE LOGIC --------------------

def fetch_nasa_apod_items(count=25, seen_ids=None, seen_titles=None):
    seen_ids = seen_ids or set()
    seen_titles = seen_titles or set()
    items = []
    url = "https://api.nasa.gov/planetary/apod"
    params = {"api_key": NASA_API_KEY, "count": count, "thumbs": "true"}
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code != 200:
            return items
        results = response.json()
        if not isinstance(results, list):
            results = [results]
        for entry in results:
            date_str = entry.get("date", "")
            title = entry.get("title", "NASA Space Discovery")
            norm_title = normalize_title(title)
            item_id = f"apod-{date_str}" if date_str else f"apod-{norm_title[:40]}"
            if item_id in seen_ids or norm_title in seen_titles:
                continue
            if any(x["id"] == item_id or normalize_title(x["title"]) == norm_title for x in items):
                continue

            media_type = entry.get("media_type", "image")
            hd_url = entry.get("hdurl") or entry.get("url") or ""
            thumb_url = entry.get("thumbnail_url") or hd_url or DEFAULT_NASA_IMAGE
            video_url = entry.get("url") if media_type == "video" else ""
            image_url = thumb_url if media_type == "video" else (hd_url or DEFAULT_NASA_IMAGE)
            explanation = entry.get("explanation") or "Detailed NASA astrophysics observation and deep-space imagery."
            copyright_owner = entry.get("copyright", "NASA / Public Domain").strip()
            items.append({
                "id": item_id,
                "nasa_id": f"APOD-{date_str}" if date_str else "NASA-APOD",
                "title": title,
                "overview": explanation,
                "date_created": date_str or "2026",
                "center": "NASA Goddard / APOD Archive",
                "photographer": copyright_owner,
                "category": "Astronomy & Astrophysics",
                "keywords": "Astronomy, Space Exploration, Deep Space, NASA APOD",
                "image_url": image_url,
                "video_url": video_url,
                "source_url": (
                    f"https://apod.nasa.gov/apod/ap{date_str.replace('-', '')[2:]}.html"
                    if len(date_str) == 10 else "https://apod.nasa.gov"
                )
            })
    except Exception as e:
        print(f"NASA APOD Request Error: {e}")
    return items


def fetch_nasa_science_items(target_count=50, seen_ids=None, seen_titles=None):
    seen_ids = seen_ids or set()
    seen_titles = seen_titles or set()
    items = fetch_nasa_apod_items(count=20, seen_ids=seen_ids, seen_titles=seen_titles)

    for topic in SPACE_TOPICS:
        for page in range(1, 6):
            if len(items) >= target_count + 40:
                return items
            url = "https://images-api.nasa.gov/search"
            params = {"q": topic, "media_type": "image", "page": page}
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.status_code != 200:
                    continue
                results = response.json().get("collection", {}).get("items", [])
                if not results:
                    break
                for entry in results:
                    data_list = entry.get("data", [])
                    if not data_list:
                        continue
                    meta = data_list[0]
                    nasa_id = meta.get("nasa_id")
                    if not nasa_id:
                        continue
                    title = meta.get("title") or f"{topic} Observation"
                    norm_title = normalize_title(title)
                    item_id = f"nasa-{nasa_id}"

                    if item_id in seen_ids or norm_title in seen_titles:
                        continue
                    if any(x["id"] == item_id or normalize_title(x["title"]) == norm_title for x in items):
                        continue

                    description = (
                        meta.get("description")
                        or meta.get("description_508")
                        or "Official NASA scientific mission imagery and research documentation."
                    )
                    if len(description.strip()) < 80:
                        continue

                    date_created = (meta.get("date_created") or "2026-01-01")[:10]
                    center = meta.get("center") or "NASA Space Center"
                    photographer = (
                        meta.get("photographer")
                        or meta.get("secondary_creator")
                        or "NASA Science Mission Directorate"
                    )
                    keywords_list = meta.get("keywords", [])
                    keywords_str = (
                        ", ".join(keywords_list[:6])
                        if keywords_list else f"{topic}, Space Science, NASA"
                    )
                    links = entry.get("links", [])
                    image_url = DEFAULT_NASA_IMAGE
                    for link in links:
                        if link.get("href"):
                            image_url = link["href"].replace(" ", "%20")
                            break

                    items.append({
                        "id": item_id,
                        "nasa_id": nasa_id,
                        "title": title,
                        "overview": description,
                        "date_created": date_created,
                        "center": center,
                        "photographer": photographer,
                        "category": topic,
                        "keywords": keywords_str,
                        "image_url": image_url,
                        "video_url": "",
                        "source_url": f"https://images.nasa.gov/details/{nasa_id}"
                    })
                    if len(items) >= target_count + 40:
                        return items
            except Exception as e:
                print(f"NASA Library Request Error ({topic}, Page {page}): {e}")
    return items


def format_science_content(item):
    video_html = ""
    if item["video_url"]:
        video_html = (
            '<h2 style="color:#f472b6;border-bottom:2px solid rgba(244,114,182,0.3);padding-bottom:8px;margin-top:35px;text-transform:uppercase;font-size:20px;">NASA Mission Video</h2>'
            f'<div style="position:relative;width:100%;height:0;padding-bottom:56.25%;margin-bottom:35px;border-radius:14px;overflow:hidden;">'
            f'<iframe src="{item["video_url"]}" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;" allowfullscreen="true"></iframe></div>'
        )
    return (
        '<div style="font-family:Segoe UI,Tahoma,sans-serif;max-width:900px;margin:auto;line-height:1.8;color:#cbd5e1;background:radial-gradient(circle at top left,#1e1b4b 0%,#0f172a 50%,#020617 100%);padding:30px;border-radius:20px;border:2px solid rgba(56,189,248,0.4);">'
        f'<h1 style="font-size:32px;text-align:center;color:#38bdf8;">{item["title"]}</h1>'
        f'<img src="{item["image_url"]}" alt="{item["title"]}" style="max-width:100%;height:auto;border-radius:14px;margin:20px auto;display:block;" />'
        f'<p><strong>Date:</strong> {item["date_created"]} | <strong>Center:</strong> {item["center"]} | <strong>Domain:</strong> {item["category"]} | <strong>NASA ID:</strong> {item["nasa_id"]}</p>'
        f'<h2 style="color:#38bdf8;border-bottom:2px solid rgba(56,189,248,0.3);padding-bottom:8px;">Full Scientific Report &amp; Cosmic Details</h2>'
        f'<p style="font-size:16px;color:#e2e8f0;">{item["overview"]}</p>'
        f'{video_html}'
        f'<p><strong>Credit:</strong> {item["photographer"]} | <strong>Keywords:</strong> {item["keywords"]}</p>'
        f'<p><a href="{item["source_url"]}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;">View Official NASA Archive</a></p></div>'
    )


def run_science(token):
    seen_ids, seen_titles = load_posted_entries(SCIENCE_POSTED_FILE)
    items = fetch_nasa_science_items(
        target_count=POSTS_PER_RUN,
        seen_ids=seen_ids,
        seen_titles=seen_titles
    )
    posted_count = 0
    for item in items:
        if posted_count >= POSTS_PER_RUN:
            break
        norm_title = normalize_title(item["title"])
        if item["id"] in seen_ids or norm_title in seen_titles:
            continue

        title = f"{item['title']} | Science & Space ({item['date_created'][:4]})"
        status = publish_post(
            SCIENCE_BLOG_ID,
            token,
            title,
            format_science_content(item),
            labels=["Science", "Space", "NASA", item["category"]]
        )
        if status == "SUCCESS":
            mark_posted(item["id"], SCIENCE_POSTED_FILE, title=title)
            seen_ids.add(item["id"])
            seen_titles.add(norm_title)
            posted_count += 1
            print(f"Posted Science & Space: {item['title']}")
            time.sleep(5)
        elif status == "QUOTA_EXCEEDED":
            break
    print(f"Finished Science & Space! Posted {posted_count} unique articles.")


def main():
    token = get_access_token()
    if POST_MODE == "science":
        run_science(token)
    else:
        run_movies(token)


if __name__ == "__main__":
    main()
