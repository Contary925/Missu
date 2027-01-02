from functions.database.runtime import get_database_repository
from functions.music.video_identity import get_video_id
from functions.music.recommendations.fallback import RecommendationChoice, FallbackGenreChoice
import math
import random
from ytmusicapi import YTMusic
import asyncio
import requests
import functools
session = requests.Session()
session.request = functools.partial(session.request, timeout=5)
yt = YTMusic(requests_session=session)
import time

MAX_ATTEMPTS = 3
RETRY_DELAY = 0.5

RECOMMENDATIONS_COUNT = 20
SEED_BATCH_SIZE = 5

FALLBACK_SEEDS = {
    "pop": [
        "https://www.youtube.com/watch?v=Zi_XLOBDo_Y",  # Michael Jackson — Billie Jean
        "https://www.youtube.com/watch?v=fPgf2meEX1w",  # Usher — My Boo
        "https://www.youtube.com/watch?v=qrO4YZeyl0I",  # Lady Gaga — Bad Romance
        "https://www.youtube.com/watch?v=5NV6Rdv1a3I",  # Daft Punk — Get Lucky
        "https://www.youtube.com/watch?v=E5i2Wa7daDA",  # Bronski Beat — Smalltown Boy
    ],

    "rock": [
        "https://www.youtube.com/watch?v=rhzmNRtIp8k",  # Foo Fighters — Times Like These
        "https://www.youtube.com/watch?v=BN1WwnEDWAM",  # The Clash — Should I Stay or Should I Go
        "https://www.youtube.com/watch?v=ySO-gryuO-c",  # Pink Floyd — Run Like Hell
        "https://www.youtube.com/watch?v=CSvFpBOe8eY",  # System Of A Down — Chop Suey!
        "https://www.youtube.com/watch?v=hTWKbfoikeg",  # Nirvana — Smells Like Teen Spirit
    ],

    "electronic": [
        "https://www.youtube.com/watch?v=FGBhQbmPwH8",  # Daft Punk — One More Time
        "https://www.youtube.com/watch?v=_ovdm2yX4MA",  # Avicii — Levels
        "https://www.youtube.com/watch?v=ub747pprmJ8",  # Fatboy Slim — Right Here, Right Now
        "https://www.youtube.com/watch?v=wmin5WkOuPw",  # The Prodigy — Firestarter
        "https://www.youtube.com/watch?v=cR2XilcGYOo",  # Skrillex — Bangarang
    ],

    "hiphop": [
        "https://www.youtube.com/watch?v=xHRkHFxD-xY",  # Macklemore — Can't Hold Us
        "https://www.youtube.com/watch?v=7YuAzR2XVAM",  # Eminem — Lose Yourself
        "https://www.youtube.com/watch?v=z5rRZdiu1UE",  # Beastie Boys — Sabotage
        "https://www.youtube.com/watch?v=fPO76Jlnz6c",  # Coolio — Gangsta's Paradise
        "https://www.youtube.com/watch?v=PWgvGjAhvIw",  # Outkast — Hey Ya!
    ],

    "indie": [
        "https://www.youtube.com/watch?v=zvCBSSwgtg4",  # The Lumineers — Ho Hey
        "https://www.youtube.com/watch?v=gGdGFtwCNBE",  # The Killers — Mr. Brightside
        "https://www.youtube.com/watch?v=HyHNuVaZJ-k",  # Gorillaz — Feel Good Inc.
        "https://www.youtube.com/watch?v=bpOSxM0rNPM",  # Arctic Monkeys — Do I Wanna Know?
        "https://www.youtube.com/watch?v=TOypSnKFHrE",  # The Strokes — Last Nite
    ],

    "jazz": [
        "https://www.youtube.com/watch?v=zqNTltOGh5c",  # Miles Davis — So What
        "https://www.youtube.com/watch?v=-DHuW1h1wHw",  # Dave Brubeck — Take Five
        "https://www.youtube.com/watch?v=VqhCQZaH4Vs",  # Duke Ellington — Take the A Train
        "https://www.youtube.com/watch?v=A3yCcXgbKrE",  # Louis Armstrong — What a Wonderful World
        "https://www.youtube.com/watch?v=4fk2prKnYnI",  # B.B. King — The Thrill Is Gone
    ],

    "classical": [
        "https://www.youtube.com/watch?v=jgyShFzdB_Q",  # Hans Zimmer — Time
        "https://www.youtube.com/watch?v=4-6JVJ1oXRM",  # Debussy — Clair de Lune
        "https://www.youtube.com/watch?v=4rgSzQwe5DQ",  # Vivaldi — Spring
        "https://www.youtube.com/watch?v=4Tr0otuiQuU",  # Beethoven — Moonlight Sonata
        "https://www.youtube.com/watch?v=nRVuUJHJX38",  # Mozart — Lacrimosa
    ],
}

async def get_recommendations_for_songs(raw_songs, message, temperature=25, no_fallback=False, excluded_songs=None):
    if temperature < 0:
        return []
    processing_message = await message.channel.send("Generating recommendations...")
    user_id = message.author.id
    songs = retrieve_urls(dedup(raw_songs))
    excluded_library_urls = retrieve_urls(
        dedup(excluded_songs if excluded_songs is not None else raw_songs)
    )
    all_song_rating_records = get_database_repository().get_song_ratings(user_id)
    ratings_by_video_id = {
        video_id: rating
        for url, rating in all_song_rating_records.items()
        if (video_id := get_video_id(url)) is not None
    }
    ratings = {
        song: ratings_by_video_id.get(get_video_id(song), 0)
        for song in songs
    }
    if temperature == 0:
        selected_seeds = sorted(
            ratings,
            key=lambda url: -ratings[url]
        )
    else:
        weights = calculate_weights_from_ratings(ratings, temperature=temperature)
        selected_seeds = weighted_sample_without_replacement(
            weights,
            len(weights)
        )
    # print("Selected seeds:")
    # for seed in selected_seeds[:5]:
    #     print(f"Url: {seed}")
    selected_songs = await collect_recommendations(
        selected_seeds,
        all_song_rating_records,
        excluded_urls=excluded_library_urls,
        count=RECOMMENDATIONS_COUNT,
    )
    await processing_message.delete()
    if len(selected_songs) >= RECOMMENDATIONS_COUNT or no_fallback:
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
            excluded_library_urls + [
                song["webpage_url"]
                for song in selected_songs
            ]
        ),
        count=remaining,
    )
    return selected_songs + fallback_songs
    

def select_random_songs(raw_songs, userID, temperature=25, count=20):
    #this returns song objects, not the URLs
    if temperature < 0:
        return []
    songs = dedup(raw_songs)
    all_song_rating_records = get_database_repository().get_song_ratings(userID)
    ratings_by_video_id = {
        video_id: rating
        for url, rating in all_song_rating_records.items()
        if (video_id := get_video_id(url)) is not None
    }
    ratings = {
        song['webpage_url']: ratings_by_video_id.get(
            get_video_id(song), 0
        )
        for song in songs
    }
    if temperature == 0:
        selected_urls = sorted(
            ratings,
            key=lambda url: -ratings[url]
        )[:count]
    else:
        weights = calculate_weights_from_ratings(ratings, temperature=temperature)
        selected_urls = weighted_sample_without_replacement(weights, count)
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
        video_id = get_video_id(url)
        if video_id is None:
            continue
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                radio = yt.get_watch_playlist(
                    videoId=video_id,
                    limit=50,
                    radio=True,
                )
                tracks = radio.get("tracks", [])
                recommendations.extend(tracks)
                print(f"Radio {video_id}: {len(tracks)} tracks")
                break
            except Exception as exc:
                print(
                    f"Radio {video_id}, attempt "
                    f"{attempt}/{MAX_ATTEMPTS} failed: "
                    f"{type(exc).__name__}: {exc}"
                )
                if attempt < MAX_ATTEMPTS:
                    time.sleep(RETRY_DELAY)
    return recommendations

def select_recommendations(recommendations, all_song_rating_records, seed_urls=None, count=20):
    # Use the same identity rules as favlists/playlists. Saved URLs may be
    # watch, youtu.be, shorts, live, embed, or music.youtube.com links.
    excluded_ids = {
        video_id
        for url in (seed_urls or [])
        if (video_id := get_video_id(url)) is not None
    }
    ratings_by_video_id = {
        video_id: rating
        for url, rating in all_song_rating_records.items()
        if (video_id := get_video_id(url)) is not None
    }
    blacklisted_ids = {
        video_id
        for video_id, rating in ratings_by_video_id.items()
        if rating < -50
    }

    unique = {}
    for track in recommendations:
        video_id = get_video_id({"id": track.get("videoId")})
        title = track.get("title")
        if (
            video_id is None
            or not title
            or video_id in excluded_ids
            or video_id in blacklisted_ids
        ):
            continue
        unique.setdefault(
            video_id,
            {
                "title": title,
                "webpage_url": f"https://www.youtube.com/watch?v={video_id}",
            },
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