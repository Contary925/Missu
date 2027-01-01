import aiohttp, re
import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(
    dotenv_path=Path.cwd() / ".env",
    override=True,
)
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY")

import aiohttp
from urllib.parse import urlparse, parse_qs

def extract_video_id(url: str) -> str | None:
    parsed = urlparse(url)
    host = parsed.netloc.lower().removeprefix("www.")

    if host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in ("youtube.com", "m.youtube.com", "music.youtube.com"):
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        else:
            parts = parsed.path.strip("/").split("/")
            video_id = (
                parts[1]
                if len(parts) == 2 and parts[0] in ("shorts", "embed", "live")
                else None
            )
    else:
        video_id = None

    if video_id and len(video_id) == 11:
        return video_id

    return None


async def get_songs_metadata(urls: list[str]) -> list[dict]:
    ids = [extract_video_id(url) for url in urls]
    ids = list(dict.fromkeys(i for i in ids if i))

    if not ids:
        return []

    if not YOUTUBE_API_KEY:
        raise RuntimeError("YOUTUBE_API_KEY is not configured")

    results_by_id = {}
    endpoint = "https://www.googleapis.com/youtube/v3/videos"

    timeout = aiohttp.ClientTimeout(total=20)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        for i in range(0, len(ids), 50):
            batch = ids[i:i + 50]

            params = {
                "part": "snippet,contentDetails,statistics,topicDetails",
                "id": ",".join(batch),
                "key": YOUTUBE_API_KEY,
            }

            async with session.get(endpoint, params=params) as resp:
                resp.raise_for_status()
                data = await resp.json()

            if "error" in data:
                raise RuntimeError(data["error"])

            for item in data.get("items", []):
                snippet = item["snippet"]
                thumbs = snippet.get("thumbnails", {})

                thumb = (
                    thumbs.get("maxres")
                    or thumbs.get("high")
                    or thumbs.get("medium")
                    or thumbs.get("default")
                    or {}
                ).get("url")

                results_by_id[item["id"]] = {
                    "id": item["id"],
                    "title": snippet["title"],
                    "channel": snippet["channelTitle"],
                    "channel_id": snippet["channelId"],
                    "duration": item["contentDetails"]["duration"],
                    "thumbnail": thumb,
                    "published_at": snippet.get("publishedAt"),
                    "views": int(
                        item.get("statistics", {}).get("viewCount", 0)
                    ),
                    "topic_categories": item.get(
                        "topicDetails", {}
                    ).get("topicCategories", []),
                    "webpage_url": (
                        f"https://www.youtube.com/watch?v={item['id']}"
                    ),
                }

    return [
        results_by_id[video_id]
        for url in urls
        if (video_id := extract_video_id(url)) in results_by_id
    ]