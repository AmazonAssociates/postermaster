import os
import time
import requests

CLIENT_ID = os.getenv("BLOGGER_CLIENT_ID")
CLIENT_SECRET = os.getenv("BLOGGER_CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("BLOGGER_REFRESH_TOKEN")
BLOG_ID = os.getenv("SCIENCE_BLOG_ID", "7458950930937100232")

# NASA API Key (set NASA_API_KEY in GitHub Secrets; falls back to DEMO_KEY)
NASA_API_KEY = os.getenv("NASA_API_KEY", "DEMO_KEY")

POSTS_PER_RUN = 50
POSTED_FILE = "posted_nasa.txt"
DEFAULT_IMAGE = "https://images-assets.nasa.gov/image/PIA12348/PIA12348~medium.jpg"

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


def already_posted(item_id):
    if not item_id:
        return False
    if not os.path.exists(POSTED_FILE):
        return False

    with open(POSTED_FILE, "r", encoding="utf-8") as f:
        return str(item_id) in [x.strip() for x in f.readlines()]


def mark_posted(item_id):
    if not item_id:
        return
    with open(POSTED_FILE, "a", encoding="utf-8") as f:
        f.write(str(item_id) + "\n")


def fetch_nasa_apod_items(count=25):
    """Fetches Astronomy Picture of the Day entries from api.nasa.gov."""
    items = []
    url = "https://api.nasa.gov/planetary/apod"
    params = {
        "api_key": NASA_API_KEY,
        "count": count,
        "thumbs": "true"
    }
    try:
        print("Fetching Astronomy Picture of the Day entries from api.nasa.gov...")
        response = requests.get(url, params=params, timeout=30)
        if response.status_code != 200:
            print(f"⚠️ NASA APOD status {response.status_code}: {response.text}")
            return items

        results = response.json()
        if not isinstance(results, list):
            results = [results]

        for entry in results:
            date_str = entry.get("date", "")
            title = entry.get("title", "NASA Space Discovery")
            item_id = f"apod-{date_str}" if date_str else f"apod-{title[:40]}"

            if already_posted(item_id) or any(x["id"] == item_id for x in items):
                continue

            media_type = entry.get("media_type", "image")
            hd_url = entry.get("hdurl") or entry.get("url") or ""
            thumb_url = entry.get("thumbnail_url") or hd_url or DEFAULT_IMAGE
            video_url = entry.get("url") if media_type == "video" else ""
            image_url = thumb_url if media_type == "video" else (hd_url or DEFAULT_IMAGE)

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
                "media_type": media_type,
                "category": "Astronomy & Astrophysics",
                "keywords": "Astronomy, Space Exploration, Deep Space, NASA APOD",
                "image_url": image_url,
                "video_url": video_url,
                "source_url": (
                    f"https://apod.nasa.gov/apod/ap{date_str.replace('-', '')[2:]}.html"
                    if len(date_str) == 10
                    else "https://apod.nasa.gov"
                )
            })
    except Exception as e:
        print(f"NASA APOD Request Error: {e}")

    return items


def fetch_nasa_science_items(target_count=50):
    """Fetches full space and science entries from NASA APIs."""
    items = fetch_nasa_apod_items(count=20)

    for topic in SPACE_TOPICS:
        for page in range(1, 5):
            if len(items) >= target_count + 25:
                return items

            print(f"Fetching NASA Science & Space archive ({topic} - Page {page})...")
            url = "https://images-api.nasa.gov/search"
            params = {
                "q": topic,
                "media_type": "image",
                "page": page
            }
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.status_code != 200:
                    continue

                collection = response.json().get("collection", {})
                results = collection.get("items", [])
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

                    item_id = f"nasa-{nasa_id}"
                    if already_posted(item_id) or any(x["id"] == item_id for x in items):
                        continue

                    title = meta.get("title") or f"{topic} Observation"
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
                        if keywords_list
                        else f"{topic}, Space Science, NASA"
                    )

                    links = entry.get("links", [])
                    image_url = DEFAULT_IMAGE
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
                        "media_type": "image",
                        "category": topic,
                        "keywords": keywords_str,
                        "image_url": image_url,
                        "video_url": "",
                        "source_url": f"https://images.nasa.gov/details/{nasa_id}"
                    })

                    if len(items) >= target_count + 25:
                        return items

            except Exception as e:
                print(f"NASA Library Request Error ({topic}, Page {page}): {e}")

    return items


def format_science_content(item):
    title = item["title"]
    overview = item["overview"]
    date_created = item["date_created"]
    center = item["center"]
    photographer = item["photographer"]
    category = item["category"]
    keywords = item["keywords"]
    nasa_id = item["nasa_id"]
    image_url = item["image_url"]
    video_url = item["video_url"]
    source_url = item["source_url"]

    video_section = ""
    if video_url:
        video_section = f"""
<h2 style="color:#f472b6; border-bottom:2px solid rgba(244,114,182,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">🛰️ NASA Mission Video Broadcast</h2>
<div style="position: relative; width: 100%; height: 0; padding-bottom: 56.25%; margin-bottom: 35px; box-shadow:0 12px 35px rgba(0,0,0,0.9); border-radius:14px; overflow:hidden; border: 2px solid rgba(244,114,182,0.4);">
  <iframe src="{video_url}" style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border:0;" allow="autoplay; encrypted-media; fullscreen; picture-in-picture" allowfullscreen="true"></iframe>
</div>
"""

    html = f"""
<div style="font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width:900px; margin:auto; line-height:1.8; color:#cbd5e1; background: radial-gradient(circle at top left, #1e1b4b 0%, #0f172a 50%, #020617 100%); padding:30px; border-radius:20px; border: 2px solid rgba(56, 189, 248, 0.4); box-shadow: 0 20px 50px rgba(0,0,0,0.8);">

<div style="text-align:center; margin-bottom:12px;">
  <span style="background: rgba(56, 189, 248, 0.2); color: #38bdf8; padding: 5px 16px; border-radius: 20px; font-size: 12px; font-weight: 800; letter-spacing: 1.5px; text-transform: uppercase; border: 1px solid #38bdf8;">
    🚀 SCIENCE &amp; SPACE DISCOVERY • {nasa_id}
  </span>
</div>

<h1 style="font-size:32px; font-weight:900; text-align:center; margin-bottom:16px; text-transform:uppercase; letter-spacing:1px; background:linear-gradient(90deg, #38bdf8, #25d366, #f472b6, #fbbf24); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">{title}</h1>

<img src="{image_url}" alt="{title}" style="max-width: 100%; height: auto; border-radius: 14px; margin-bottom: 25px; display: block; margin-left:auto; margin-right:auto; box-shadow: 0 12px 35px rgba(0,0,0,0.8); border: 2px solid rgba(56, 189, 248, 0.3);" />

<!-- QUICK SCIENTIFIC METADATA GRID -->
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-bottom: 25px;">
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #38bdf8; font-size: 14px; color:#cbd5e1;">
    📅 <strong>Observation Date:</strong><br><span style="color:#f8fafc; font-weight:600;">{date_created}</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #fbbf24; font-size: 14px; color:#cbd5e1;">
    🏛️ <strong>Research Center:</strong><br><span style="color:#fbbf24; font-weight:bold;">{center}</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #25d366; font-size: 14px; color:#cbd5e1;">
    🔭 <strong>Mission Domain:</strong><br><span style="color:#f8fafc; font-weight:600;">{category}</span>
  </div>
  <div style="background: rgba(15, 23, 42, 0.85); padding: 14px; border-radius: 12px; border-left: 4px solid #f472b6; font-size: 14px; color:#cbd5e1;">
    🛰️ <strong>NASA Archive ID:</strong><br><span style="color:#f8fafc; font-weight:600;">{nasa_id}</span>
  </div>
</div>

<!-- FULL SCIENTIFIC EXPLANATION -->
<h2 style="color:#38bdf8; border-bottom:2px solid rgba(56,189,248,0.3); padding-bottom:8px; text-transform:uppercase; font-size:20px; margin-top:25px;">🌌 Full Scientific Report &amp; Cosmic Details</h2>
<p style="font-size:16px; color:#e2e8f0; font-weight:500; line-height:1.8; background: rgba(15, 23, 42, 0.5); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.05);">{overview}</p>

{video_section}

<!-- ARCHIVE SPECIFICATIONS & CREDITS -->
<h2 style="color:#fbbf24; border-bottom:2px solid rgba(251,191,36,0.3); padding-bottom:8px; margin-top:35px; text-transform:uppercase; font-size:20px;">📊 Mission Specifications &amp; Telemetry</h2>
<div style="background: rgba(15, 23, 42, 0.85); padding: 18px; border-radius: 12px; font-size: 14.5px; color:#cbd5e1; line-height: 1.7; border: 1px solid rgba(255,255,255,0.05);">
  <ul style="margin: 0; padding-left: 20px;">
    <li><strong>Data Source:</strong> <span style="color:#f8fafc;">NASA Open Data Portal (api.nasa.gov)</span></li>
    <li><strong>Credit / Imaging Team:</strong> <span style="color:#f8fafc;">{photographer}</span></li>
    <li><strong>Research Keywords:</strong> <span style="color:#f8fafc;">{keywords}</span></li>
    <li><strong>Official NASA Record:</strong> <a href="{source_url}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8; font-weight:700;">View Full High-Resolution Archive</a></li>
  </ul>
</div>

</div>
"""
    return html


def post_to_blogger(item, token):
    item_id = item["id"]

    if already_posted(item_id):
        print(f"Duplicate skipped: {item['title']}")
        return "SKIPPED"

    url = f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}/posts/"
    headers = {"Authorization": f"Bearer {token}"}

    body = {
        "title": f"{item['title']} | Science & Space ({item['date_created'][:4]})",
        "content": format_science_content(item),
        "labels": ["Science", "Space", "NASA", item["category"]]
    }

    response = requests.post(url, headers=headers, json=body, timeout=30)

    if response.status_code == 429:
        print("Rate limited (429). Waiting 15 seconds...")
        time.sleep(15)
        return post_to_blogger(item, token)

    if response.status_code == 403 and "Limit" in response.text:
        print("Blogger daily publishing quota reached for today.")
        return "QUOTA_EXCEEDED"

    if response.ok:
        mark_posted(item_id)
        print(f"Posted Science & Space Article: {item['title']}")
        return "SUCCESS"
    else:
        print(f"Failed to post {item['title']}: {response.text}")
        return "ERROR"


def main():
    target_posts = POSTS_PER_RUN
    token = get_access_token()
    items = fetch_nasa_science_items(target_count=target_posts)

    print(f"Found {len(items)} unposted Science & Space entries from NASA.")

    posted_count = 0

    for item in items:
        if posted_count >= target_posts:
            break

        try:
            status = post_to_blogger(item, token)
            if status == "SUCCESS":
                posted_count += 1
                time.sleep(3)
            elif status == "QUOTA_EXCEEDED":
                break
        except Exception as e:
            print(f"Posting Error: {e}")

    print(f"Finished! Successfully posted {posted_count} new Science & Space articles.")


if __name__ == "__main__":
    main()
