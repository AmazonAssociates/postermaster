import os
import time
import requests

CLIENT_ID = os.getenv("BLOGGER_CLIENT_ID")
CLIENT_SECRET = os.getenv("BLOGGER_CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("BLOGGER_REFRESH_TOKEN")
BLOG_ID = os.getenv("BLOGGER_BLOG_ID")

# Multi-Key Rotation Support for TMDB
TMDB_KEYS = [
    "ea220cf0b8ca48bb8aa393a5228b688b",
    "34ec842764ccb43044ef60aedd440182",
    "4e44d9029b1270a757cddc766a1bcb63"
]

# Fallback to environment variable if available
env_tmdb = os.getenv("TMDB_API_KEY")
if env_tmdb and env_tmdb not in TMDB_KEYS:
    TMDB_KEYS.insert(0, env_tmdb)

POSTED_FILE = "posted_movies.txt"
DEFAULT_IMAGE = "https://picsum.photos/1200/700"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w1280"

# Official App Links & Platforms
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


def get_access_token():
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "grant_type": "refresh_token"
        }
    )
    response.raise_for_status()
    return response.json()["access_token"]


def already_posted(movie_id):
    if not movie_id:
        return False
    if not os.path.exists(POSTED_FILE):
        return False

    with open(POSTED_FILE, "r", encoding="utf-8") as f:
        return str(movie_id) in [x.strip() for x in f.readlines()]


def mark_posted(movie_id):
    if not movie_id:
        return
    with open(POSTED_FILE, "a", encoding="utf-8") as f:
        f.write(str(movie_id) + "\n")


def make_tmdb_request(endpoint, params=None):
    """Helper that rotates through all TMDB API keys if rate limits or errors occur."""
    if params is None:
        params = {}

    for key in TMDB_KEYS:
        params["api_key"] = key
        url = f"https://api.themoviedb.org/3/{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                print("⚠️ TMDB Key rate limited. Rotating key...")
                continue
        except Exception as e:
            print(f"TMDB Request Error with key: {e}")
            continue
    return {}


def fetch_movie_details(movie_id):
    return make_tmdb_request(f"movie/{movie_id}")


def fetch_movies(target_count=150):
    movies = []
    # Rotate across multiple TMDB endpoints and pages so we find at least 150 unposted movies
    endpoints = [
        ("trending/movie/day", {}),
        ("movie/popular", {}),
        ("movie/top_rated", {}),
        ("discover/movie", {"sort_by": "popularity.desc"})
    ]

    for endpoint, base_params in endpoints:
        for page in range(1, 10):
            if len(movies) >= target_count + 30:  # Buffer for skipped duplicates
                return movies

            print(f"Fetching movies from TMDB ({endpoint} - Page {page})...")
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

                if already_posted(movie_id) or any(m["id"] == movie_id for m in movies):
                    continue

                details = fetch_movie_details(movie_id)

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
                image_url = f"{TMDB_IMAGE_BASE}{poster_path}" if poster_path else DEFAULT_IMAGE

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

                if len(movies) >= target_count + 30:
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

    # Updated to VidLink HD Stream Server
    stream_url = f"https://vidlink.pro/movie/{movie_id}?autoplay=true"

    runtime_display = f"{runtime} mins" if runtime else "Standard Feature"
    budget_display = f"${budget:,}" if budget and budget > 0 else "N/A"
    revenue_display = f"${revenue:,}" if revenue and revenue > 0 else "N/A"

    html = f"""
<div style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width:900px; margin:auto; line-height:1.8; color:#cbd5e1; background: radial-gradient(circle at top left, #1e1b4b 0%, #0f172a 50%, #020617 100%); padding:30px; border-radius:20px; border: 2px solid rgba(56, 189, 248, 0.4); box-shadow: 0 20px 50px rgba(0,0,0,0.8);">

<h1 style="font-size:34px; font-weight:900; text-align:center; margin-bottom:10px; text-transform:uppercase; letter-spacing:1px; background:linear-gradient(90deg, #38bdf8, #25d366, #f472b6, #fbbf24); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">{title}</h1>

{f'<p style="text-align:center; font-style:italic; color:#38bdf8; font-size:16px; margin-bottom:20px; font-weight:600;">"{tagline}"</p>' if tagline else ''}

<img src="{image_url}" alt="{title}" style="max-width: 100%; height: auto; border-radius: 14px; margin-bottom: 25px; display: block; margin-left:auto; margin-right:auto; box-shadow: 0 12px 35px rgba(0,0,0,0.8); border: 2px solid rgba(56, 189, 248, 0.3);" />

<!-- QUICK METADATA GRID -->
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 25px;">
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #38bdf8; font-size: 14px; color:#cbd5e1;">
    📅 <strong>Release Date:</strong><br><span style="color:#f8fafc; font-weight:600;">{release_date}</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #fbbf24; font-size: 14px; color:#cbd5e1;">
    ⭐ <strong>TMDB Score:</strong><br><span style="color:#fbbf24; font-weight:bold;">{vote_average} / 10</span> <span style="font-size:11px; color:#94a3b8;">({vote_count} votes)</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #25d366; font-size: 14px; color:#cbd5e1;">
    ⏱️ <strong>Runtime:</strong><br><span style="color:#f8fafc; font-weight:600;">{runtime_display}</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #f472b6; font-size: 14px; color:#cbd5e1;">
    🎬 <strong>Genres:</strong><br><span style="color:#f8fafc; font-weight:600;">{genres}</span>
  </div>
</div>

<!-- DETAILED STORY OVERVIEW -->
<h2 style="color:#38bdf8; border-bottom:2px solid rgba(56,189,248,0.3); padding-bottom:8px; text-transform:uppercase; font-size:20px; margin-top:25px;">📖 Comprehensive Story Overview</h2>
<p style="font-size:16px; color:#e2e8f0; font-weight:500; line-height:1.7; background: rgba(15, 23, 42, 0.5); padding: 18px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">{overview}</p>

<!-- PRODUCTION & FINANCIAL STATS -->
<h2 style="color:#fbbf24; border-bottom:2px solid rgba(251,191,36,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">📊 Movie Specifications &amp; Production</h2>
<div style="background: rgba(15, 23, 42, 0.85); padding: 18px; border-radius: 12px; font-size: 14.5px; color:#cbd5e1; line-height: 1.6; border: 1px solid rgba(255,255,255,0.05);">
  <ul style="margin: 0; padding-left: 20px;">
    <li><strong>Production Status:</strong> <span style="color:#f8fafc;">{status}</span></li>
    <li><strong>Production Companies:</strong> <span style="color:#f8fafc;">{companies}</span></li>
    <li><strong>Production Budget:</strong> <span style="color:#f8fafc;">{budget_display}</span></li>
    <li><strong>Box Office Revenue:</strong> <span style="color:#f8fafc;">{revenue_display}</span></li>
  </ul>
</div>

<!-- STREAMING PLAYER WITH VIDLINK HD & 10-MINUTE TIMER -->
<h2 style="color:#f472b6; border-bottom:2px solid rgba(244,114,182,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">🍿 Watch / Stream Online in HD</h2>
<div id="filmbox-player-container" style="position: relative; width: 100%; height: 0; padding-bottom: 56.25%; margin-bottom: 35px; box-shadow:0 12px 35px rgba(0,0,0,0.9); border-radius:14px; overflow:hidden; border: 2px solid rgba(244,114,182,0.4);">

  <iframe id="filmbox-video-frame" src="{stream_url}" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" allow="autoplay; encrypted-media; fullscreen; picture-in-picture; web-share" allowfullscreen="true"></iframe>

  <!-- PAYWALL OVERLAY MODAL (Initially Hidden) -->
  <div id="filmbox-paywall-modal" style="display:none; position:absolute; top:0; left:0; width:100%; height:100%; background:rgba(2, 6, 23, 0.95); z-index:9999; padding:20px; box-sizing:border-box; overflow-y:auto; text-align:center;">
    <div style="max-width:600px; margin:20px auto; background:linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); border:2px solid #38bdf8; border-radius:20px; padding:25px; box-shadow:0 15px 40px rgba(56,189,248,0.4);">

      <span style="background:rgba(56,189,248,0.2); color:#38bdf8; padding:5px 15px; border-radius:20px; font-size:11px; font-weight:800; text-transform:uppercase; border:1px solid #38bdf8;">
        ⏳ Free 10-Minute Trial Ended
      </span>

      <h2 style="color:#ffffff; font-size:24px; margin:15px 0 10px 0; text-transform:uppercase;">Unlock Unlimited HD Streaming</h2>
      <p style="color:#94a3b8; font-size:13.5px; margin-bottom:20px;">Your free viewing window has expired. Choose a VIP Pass below to continue watching instantly!</p>

      <!-- VIP PASSES OPTIONS GRID -->
      <div style="display:flex; flex-direction:column; gap:10px; max-height:300px; overflow-y:auto; padding-right:5px;">

        <a href="https://www.paypal.com/ncp/payment/GGNT396SFSNCC" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #a855f7; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#e879f9; font-weight:800; font-size:14px;">✨ Trial VIP Pass</span>
          <span style="background:#a855f7; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.10 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/NUZ4E4JMHTB92" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #38bdf8; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#38bdf8; font-weight:800; font-size:14px;">🔥 Daily VIP Pass</span>
          <span style="background:#38bdf8; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.40 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/LMANQFKU3MMNS" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #22c55e; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#4ade80; font-weight:800; font-size:14px;">⚡ Weekend VIP Pass</span>
          <span style="background:#22c55e; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$0.90 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/K8PHR3W33B83A" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #eab308; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#facc15; font-weight:800; font-size:14px;">👑 Weekly Master VIP</span>
          <span style="background:#eab308; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$1.90 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/6JY7ZUPLGM78U" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #ec4899; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#f472b6; font-weight:800; font-size:14px;">💎 Monthly VIP Pass</span>
          <span style="background:#ec4899; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$5.80 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/V3V43NQ97MAWC" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #06b6d4; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#22d3ee; font-weight:800; font-size:14px;">🏆 Annual Diamond VIP</span>
          <span style="background:#06b6d4; color:#0f172a; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$42.30 USD</span>
        </a>

        <a href="https://www.paypal.com/ncp/payment/EDTSB5JV9CC8G" target="_blank" style="display:flex; justify-content:space-between; align-items:center; background:rgba(15,23,42,0.9); border:1px solid #f97316; padding:12px 18px; border-radius:12px; text-decoration:none;">
          <span style="color:#fb923c; font-weight:800; font-size:14px;">🚀 Lifetime VIP Pass (Best Value)</span>
          <span style="background:#f97316; color:#fff; padding:6px 14px; border-radius:20px; font-weight:900; font-size:13px;">$76.90 USD</span>
        </a>

      </div>

    </div>
  </div>

</div>

<!-- OFFICIAL APPS & GAMES SECTION (FILM BOX, SHELF SORT, MEGA MART SORT, WORLD SCRIPTURES, WOODSLIDE & WATCH & EARN) -->
<div style="background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); padding: 35px 20px; border-radius: 20px; text-align: center; margin-top: 40px; box-shadow: 0 15px 40px rgba(56, 189, 248, 0.3); border: 2px solid #38bdf8;">

  <span style="background: rgba(56, 189, 248, 0.2); color: #38bdf8; padding: 6px 18px; border-radius: 20px; font-size: 12px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; border: 1px solid #38bdf8; display: inline-block; margin-bottom: 15px;">
    📲 OFFICIAL ANDROID APPS &amp; GAMES
  </span>

  <h2 style="font-size: 26px; font-weight: 900; margin: 10px 0 25px 0; background: linear-gradient(90deg, #38bdf8, #25d366, #fbbf24); -webkit-background-clip:text; -webkit-text-fill-color:transparent; text-transform: uppercase;">
    Install Our Official Apps
  </h2>

  <div style="display: flex; flex-direction: column; gap: 18px; text-align: left; max-width: 720px; margin: 0 auto;">

    <!-- FILM BOX -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #38bdf8;">
      <div style="color: #38bdf8; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">🎬 Film Box</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        Stream thousands of blockbusters in crisp HD quality, connect with fellow movie fans, and get instant release notifications!
      </p>
      <a href="{FILM_BOX_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #25d366, #128c7e); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        🚀 INSTALL FILM BOX
      </a>
    </div>

    <!-- SHELF SORT -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #a855f7;">
      <div style="color: #e879f9; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">🎮 Shelf Sort - Strategy &amp; Puzzle</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        Challenge your tactical sorting skills in Shelf Sort, an addictive puzzle game featuring multiple difficulty modes, strategic shelf organization, and immersive brain-teasing fun!
      </p>
      <a href="{SHELF_SORT_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #a855f7, #7e22ce); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        🎮 INSTALL SHELF SORT
      </a>
    </div>

    <!-- MEGA MART SORT -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #10b981;">
      <div style="color: #34d399; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">🛒 Mega Mart Sort - Supermarket Puzzle</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        Master fast-paced retail organization in Mega Mart Sort! Match, stack, and clear vibrant supermarket aisles across escalating levels designed to sharpen your focus and strategy.
      </p>
      <a href="{MEGA_MART_SORT_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #10b981, #059669); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        🛒 INSTALL MEGA MART SORT
      </a>
    </div>

    <!-- WORLD SCRIPTURES -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #fbbf24;">
      <div style="color: #fbbf24; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">📖 World Scriptures - Multifaith Library</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        World Scriptures brings sacred texts from world religions—including Christianity, Judaism, Islam, and more—into one clean digital library for reading, listening, and study. Explore the Holy Bible (Old and New Testaments across Modern English, King James Version, and Bible in Basic English), the Holy Quran (English Pickthall translation and Arabic Uthmani text), and multilingual editions like Portuguese (Bíblia Almeida) and French (Bible de l'Épée). Includes audio narration, illustrated story cards, instant verse search, light/dark modes, and Download All for offline access.
      </p>
      <a href="{WORLD_SCRIPTURES_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #f59e0b, #d97706); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        📖 INSTALL WORLD SCRIPTURES
      </a>
    </div>

    <!-- WOODSLIDE -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #f472b6;">
      <div style="color: #f472b6; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">🪵 Woodslide - Sliding Puzzle</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        Slide wooden tiles smoothly into place across Classic, Time Attack, Move Limit, Word Builder, Blind Memory, Zen, and Daily Puzzle modes on 3×3 to 6×6 boards with Easy through Master difficulty, Numbers, Letters, Emoji, and Picture tiles (Sunset, Galaxy, Aurora), Undo, Hint, and best-move tracking.
      </p>
      <a href="{WOODSLIDE_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #ec4899, #db2777); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        🪵 INSTALL WOODSLIDE
      </a>
    </div>

    <!-- WATCH & EARN -->
    <div style="background: rgba(15, 23, 42, 0.85); padding: 20px; border-radius: 16px; border: 1px solid #06b6d4;">
      <div style="color: #22d3ee; font-size: 18px; font-weight: 900; text-transform: uppercase; margin-bottom: 6px;">💰 Watch &amp; Earn</div>
      <p style="color: #cbd5e1; font-size: 13.5px; margin: 0 0 14px 0; line-height: 1.5;">
        Create your account, select your country with full international phone support, watch ads to earn rewards, track your balance and history, and request withdrawals from a vibrant dashboard.
      </p>
      <a href="{WATCH_EARN_LINK}" target="_blank" rel="noopener noreferrer" style="background: linear-gradient(90deg, #06b6d4, #0284c7); color: #ffffff; padding: 11px 24px; font-size: 13px; font-weight: 900; text-decoration: none; border-radius: 30px; display: inline-block; text-transform: uppercase; letter-spacing: 0.8px; border: 1px solid #ffffff;">
        💰 INSTALL WATCH &amp; EARN
      </a>
    </div>

  </div>

</div>

<!-- BLOGGER, SOCIAL COMMUNITY & PAYPAL LINKS HUB -->
<div style="background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%); padding: 28px 20px; border-radius: 20px; text-align: center; margin-top: 30px; box-shadow: 0 15px 40px rgba(56, 189, 248, 0.25); border: 2px solid rgba(56, 189, 248, 0.5);">

  <h3 style="font-size: 20px; font-weight: 900; margin: 0 0 15px 0; color: #ffffff; text-transform: uppercase; letter-spacing: 0.8px;">
    🌐 Official Links &amp; Community Hub
  </h3>

  <div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 12px;">
    <a href="{BLOGGER_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(56, 189, 248, 0.2); color: #38bdf8; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #38bdf8;">🌐 𝗕𝗟𝗢𝗚𝗚𝗘𝗥 𝗪𝗘𝗕𝗦𝗜𝗧𝗘</a>
    <a href="{FB_PAGE_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(24, 119, 242, 0.2); color: #60a5fa; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #1877f2;">📘 𝗙𝗔𝗖𝗘𝗕𝗢𝗢𝗞 𝗣𝗔𝗚𝗘</a>
    <a href="{FB_GROUP_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(0, 132, 255, 0.2); color: #38bdf8; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #0084ff;">👥 𝗙𝗔𝗖𝗘𝗕𝗢𝗢𝗞 𝗚𝗥𝗢𝗨𝗣</a>
    <a href="{WHATSAPP_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(37, 211, 102, 0.2); color: #4ade80; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #25d366;">💬 𝗪𝗛𝗔𝗧𝗦𝗔𝗣𝗣 𝗩𝗜𝗣</a>
    <a href="{WHATSAPP_CHANNEL_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(37, 211, 102, 0.2); color: #4ade80; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #25d366;">📢 𝗪𝗛𝗔𝗧𝗦𝗔𝗣𝗣 𝗖𝗛𝗔𝗡𝗡𝗘𝗟</a>
    <a href="{INSTAGRAM_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(225, 48, 108, 0.2); color: #f43f5e; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #e1306c;">📸 𝗜𝗡𝗦𝗧𝗔𝗚𝗥𝗔𝗠</a>
    <a href="{PAYPAL_LINK}" target="_blank" rel="noopener noreferrer" style="background: rgba(245, 158, 11, 0.2); color: #fbbf24; padding: 10px 18px; border-radius: 25px; font-size: 13px; font-weight: 800; text-decoration: none; border: 1px solid #f59e0b;">☕ 𝗦𝗨𝗣𝗣𝗢𝗥𝗧 𝗣𝗔𝗬𝗣𝗔𝗟</a>
  </div>

</div>

</div>

<!-- JAVASCRIPT TIMER & SHIELD LOGIC -->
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
    return html


def post_to_blogger(movie, token):
    movie_id = movie["id"]

    if already_posted(movie_id):
        print(f"Duplicate skipped: {movie['title']}")
        return "SKIPPED"

    url = f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}/posts/"
    headers = {"Authorization": f"Bearer {token}"}

    body = {
        "title": f"Watch {movie['title']} ({movie['release_date'][:4] if movie['release_date'] and len(movie['release_date']) >= 4 else '2026'}) Full Movie Online",
        "content": format_movie_content(movie)
    }

    response = requests.post(url, headers=headers, json=body)

    if response.status_code == 429:
        print("Rate limited (429). Waiting 15 seconds...")
        time.sleep(15)
        return post_to_blogger(movie, token)

    if response.status_code == 403 and "Limit" in response.text:
        print("🛑 Blogger daily publishing quota reached for today.")
        return "QUOTA_EXCEEDED"

    if response.ok:
        mark_posted(movie_id)
        print(f"✅ Posted Movie: {movie['title']}")
        return "SUCCESS"
    else:
        print(f"❌ Failed to post {movie['title']}: {response.text}")
        return "ERROR"


def main():
    target_posts = 150
    token = get_access_token()
    movies = fetch_movies(target_count=target_posts)

    print(f"Found {len(movies)} unposted movies from TMDB.")

    posted_count = 0

    for movie in movies:
        if posted_count >= target_posts:
            break

        try:
            status = post_to_blogger(movie, token)
            if status == "SUCCESS":
                posted_count += 1
                time.sleep(3)
            elif status == "QUOTA_EXCEEDED":
                break
        except Exception as e:
            print(f"Posting Error: {e}")

    print(f"Finished! Successfully posted {posted_count} new movies today.")


if __name__ == "__main__":
    main()
