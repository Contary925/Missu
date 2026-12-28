from classes.user import User
from functions.music.recommendations.fallback import RecommendationChoice, FallbackGenreChoice
import math
import random
import re
from ytmusicapi import YTMusic
import asyncio
yt = YTMusic()
from urllib.parse import urlparse, parse_qs
import discord

RECOMMENDATIONS_COUNT = 20
SEED_BATCH_SIZE = 5

FALLBACK_SEEDS = {
    "pop": [
        "https://www.youtube.com/watch?v=Zi_XLOBDo_Y",  # Michael Jackson — Billie Jean
        "https://www.youtube.com/watch?v=fPqf2meEX1w",  # Usher — My Boo
        "https://www.youtube.com/watch?v=PgagPdVM7bk",  # Fleetwood Mac — Dreams
    ],

    "rock": [
        "https://www.youtube.com/watch?v=rhzmNRtIp8k",  # Foo Fighters — Times Like These
        "https://www.youtube.com/watch?v=BN1WwnEDWAM",  # The Clash — Should I Stay or Should I Go
        "https://www.youtube.com/watch?v=ySO-gryuO-c",  # Pink Floyd — Run Like Hell
        "https://www.youtube.com/watch?v=rgFQ6WmxdMs",  # Shinedown — Simple Man
        "https://www.youtube.com/watch?v=CSvFpBOe8eY",  # System Of A Down — Chop Suey!
    ],

    "electronic": [
        "https://www.youtube.com/watch?v=QOcQDbpDH_o",  # Skrillex — Cinema
    ],

    "hiphop": [
        "https://www.youtube.com/watch?v=xHRkHFxD-xY",  # Macklemore — Can't Hold Us
    ],

    "indie": [
        "https://www.youtube.com/watch?v=zycBSSwgtg4",  # The Lumineers — Ho Hey
        "https://www.youtube.com/watch?v=PgagPdVM7bk",  # Fleetwood Mac — Dreams
    ],

    "jazz": [
        "https://www.youtube.com/watch?v=ylXk1LBvIqU",  # Miles Davis — So What
    ],

    "classical": [
        "https://www.youtube.com/watch?v=jgyShFzdB_Q",  # Hans Zimmer — Time
    ],
}

async def get_recommendations_for_songs(raw_songs, message):
    processing_message = await message.channel.send("Generating recommendations...")
    user_id = message.author.id
    songs = retrieve_urls(dedup(raw_songs))
    songs = [] #bogo always-nothing-to-choose-from thing
    all_song_rating_records = User(user_id).song_ratings
    ratings = {
        song: all_song_rating_records.get(song, 0)
        for song in songs
    }
    weights = calculate_weights_from_ratings(ratings)
    selected_seeds = weighted_sample_without_replacement(
        weights,
        len(weights)
    )
    selected_songs = await collect_recommendations(
        selected_seeds,
        all_song_rating_records,
        excluded_urls=songs,
        count=RECOMMENDATIONS_COUNT,
    )
    await processing_message.delete()
    if len(selected_songs) >= RECOMMENDATIONS_COUNT:
        return selected_songs
    choice = await ask_recommendation_choice(
        message,
        len(selected_songs)
    )
    if choice == "keep":
        return selected_songs
    if choice != "fallback":
        return []
    selected_genres = await ask_fallback_genres(message)
    if selected_genres is None:
        return selected_songs
    fallback_seeds = get_fallback_seeds(selected_genres)
    remaining = RECOMMENDATIONS_COUNT - len(selected_songs)
    fallback_songs = await collect_recommendations(
        fallback_seeds,
        all_song_rating_records,
        excluded_urls=(
            songs + [
                song["webpage_url"]
                for song in selected_songs
            ]
        ),
        count=remaining,
    )
    return selected_songs + fallback_songs
    

def select_random_songs(raw_songs, userID):
    #this returns song objects, not the URLs
    songs = dedup(raw_songs)
    all_song_rating_records = User(userID).song_ratings
    ratings = {
        song['webpage_url']: all_song_rating_records.get(
            song['webpage_url'], 0
        )
        for song in songs
    }
    weights = calculate_weights_from_ratings(ratings, temperature=25)
    selected_urls = weighted_sample_without_replacement(weights, 20)
    songs_by_url = {song['webpage_url']: song for song in songs}
    return [songs_by_url[url] for url in selected_urls]

def dedup(items):
    #returns the same kind of items, just removes duplicates
    res = []
    for item in items:
        if not item in res:
            res.append(item)
    return res

def retrieve_urls(songs):
    urls = []
    for song in songs:
        urls.append(song["webpage_url"])
    return urls

def calculate_weights_from_ratings(ratings, temperature=25.0):
    if not ratings:
        return {}
    # Controls how strongly ratings affect selection. Low temperature = higher ratings strictly dominate
    weights = {}
    for song_url, rating in ratings.items():
        rating = float(rating)
        # Exponential transformation guarantees positive weights.
        weight = math.exp(max(-50, min(50, rating / temperature)))
        weights[song_url] = weight
    return weights

def weighted_sample_without_replacement(weights, k):
    #important - this cannot return duplicates
    population = list(weights.keys())
    sampling_weights = list(weights.values())
    selected = []
    for _ in range(min(k, len(population))):
        index = random.choices(
            range(len(population)),
            weights=sampling_weights,
            k=1
        )[0]
        selected.append(population.pop(index))
        sampling_weights.pop(index)
    return selected

def get_radio_recommendations(seed_urls):
    recommendations = []
    for url in seed_urls:
        match = re.search(r"[?&]v=([a-zA-Z0-9_-]{11})", url)
        if not match:
            continue
        video_id = match.group(1)
        try:
            radio = yt.get_watch_playlist(
                videoId=video_id,
                limit=50,
                radio=True,
            )
            tracks = radio.get("tracks", [])
            recommendations.extend(tracks)
            print(f"Radio {video_id}: {len(tracks)} tracks")
        except Exception as exc:
            print(f"Radio {video_id} failed: {type(exc).__name__}: {exc}")
    return recommendations

def select_recommendations(recommendations, all_song_rating_records, seed_urls=None, count=20):
    def get_video_id(url):
        if not url:
            return None
        parsed = urlparse(url)
        if parsed.hostname in (
            "youtube.com",
            "www.youtube.com",
            "music.youtube.com",
        ):
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.hostname in ("youtu.be", "www.youtu.be"):
            return parsed.path.strip("/").split("/")[0]
        return None
    excluded_ids = {
        video_id
        for url in (seed_urls or [])
        if (video_id := get_video_id(url))
    }
    all_song_rating_records_by_video_id = {
        video_id: rating
        for url, rating in all_song_rating_records.items()
        if (video_id := get_video_id(url)) is not None
    }
    blacklisted_ids = {
        video_id
        for video_id, rating in all_song_rating_records_by_video_id.items()
        if rating < -50
    }
    unique = {}
    for track in recommendations:
        video_id = track.get("videoId")
        title = track.get("title")
        if not video_id or not title or video_id in excluded_ids or video_id in blacklisted_ids:
            continue
        unique.setdefault(
            video_id,
            {
                "title": title,
                "webpage_url": f"https://www.youtube.com/watch?v={video_id}",
            }
        )
    candidates = list(unique.values())
    return random.sample(candidates, min(count, len(candidates)))

async def collect_recommendations(
    seed_urls,
    all_song_rating_records,
    excluded_urls,
    count
):
    selected_songs = []
    used_urls = set(excluded_urls)

    for i in range(0, len(seed_urls), SEED_BATCH_SIZE):
        if len(selected_songs) >= count:
            break

        seed_batch = seed_urls[i:i + SEED_BATCH_SIZE]

        recommendations = await asyncio.to_thread(
            get_radio_recommendations,
            seed_batch
        )

        remaining = count - len(selected_songs)

        new_songs = select_recommendations(
            recommendations,
            all_song_rating_records,
            seed_urls=list(used_urls),
            count=remaining,
        )

        selected_songs.extend(new_songs)
        used_urls.update(
            song["webpage_url"] for song in new_songs
        )

    return selected_songs

async def ask_recommendation_choice(message, found_count):
    if found_count:
        content = (
            f"Found {found_count} out of {RECOMMENDATIONS_COUNT} "
            "recommendations.\n"
            "Would you like to keep them or complete the list "
            "using fallback recommendations?"
        )
    else:
        content = (
            "Couldn't find any recommendations based on your songs.\n"
            "Would you like to cancel or try a standard set instead?"
        )

    view = RecommendationChoice(
        message.author.id,
        found_count
    )

    view.message = await message.channel.send(
        content=content,
        view=view
    )

    await view.wait()
    return view.result

async def ask_fallback_genres(message):
    view = FallbackGenreChoice(message.author.id)

    view.message = await message.channel.send(
        content=(
            "**Choose your genres!**\n"
            "Select one or more genres, or leave everything "
            "unselected to explore all genres."
        ),
        view=view
    )

    await view.wait()

    if not view.confirmed:
        return None

    return view.selected_genres

def get_fallback_seeds(selected_genres):
    if selected_genres:
        seeds = [
            seed
            for genre in selected_genres
            for seed in FALLBACK_SEEDS.get(genre, [])
        ]
    else:
        seeds = [
            seed
            for genre_seeds in FALLBACK_SEEDS.values()
            for seed in genre_seeds
        ]

    seeds = list(dict.fromkeys(seeds))
    random.shuffle(seeds)

    return seeds