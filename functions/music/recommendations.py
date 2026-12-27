from classes.user import User
import math
import random
import re
from ytmusicapi import YTMusic
yt = YTMusic()
from urllib.parse import urlparse, parse_qs

def get_recommendations_for_songs(raw_songs, userID):
    songs = retrieve_urls(dedup(raw_songs))
    all_song_rating_records = User(userID).song_ratings
    ratings = {
        song: all_song_rating_records.get(song, 0)
        for song in songs
    }
    weights = calculate_weights_from_ratings(ratings)
    selected = weighted_sample_without_replacement(weights, 10)
    main, reserve = split_seeds(selected, ratings)
    recommendations = get_radio_recommendations(main)
    selected_songs = select_recommendations(
        recommendations,
        all_song_rating_records,
        seed_urls=songs,
        count=20,
    )
    if len(selected_songs) < 20 and reserve:
        reserve_recommendations = get_radio_recommendations(reserve)
        reserve_selected_songs = select_recommendations(
            reserve_recommendations,
            all_song_rating_records,
            seed_urls=songs + [
                song["webpage_url"] for song in selected_songs
            ],
            count=20 - len(selected_songs),
        )
        selected_songs.extend(reserve_selected_songs)
    return selected_songs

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
    weights = calculate_weights_from_ratings(ratings, temperature=50)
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

def split_seeds(songs, ratings):
    random.shuffle(songs) #ensuring that equal ratings come in random order too
    songs.sort(
        key=lambda song: ratings.get(song, 0),
        reverse=True
    )
    main = songs[:5]
    reserve = songs[5:10]
    return main, reserve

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