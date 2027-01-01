from functions.database.runtime import get_database_repository
from functions.profile.get_songs_metadata import get_songs_metadata
from functions.profile.music_analyzer import analyze_users_music


async def build_music_profile(user) -> tuple[list, list, str, dict]:
    # Genres and moods still come from saved songs and personal ratings.
    # Listening statistics are collected independently by SQLCipher.
    repository = get_database_repository()
    music_stats = repository.get_user_music_stats(user.id, top_limit=5)

    preferred_songs_urls = get_preferred_songs(user, 50)
    if len(preferred_songs_urls) == 0:
        return (
            [],
            [],
            "Недостаточно данных для определения музыкальных предпочтений.",
            music_stats,
        )

    preferred_songs_data = await get_songs_metadata(preferred_songs_urls)
    all_song_rating_records = user.song_ratings
    preferred_songs_ratings = {
        song_url: all_song_rating_records.get(song_url, 0)
        for song_url in preferred_songs_urls
    }
    ratings_by_url = preferred_songs_ratings
    ai_input = {
        "songs": [
            {
                "title": song["title"],
                "channel": song["channel"],
                "duration": song["duration"],
                "published_at": song["published_at"],
                "views": song["views"],
                "topic_categories": song["topic_categories"],
                "rating": ratings_by_url.get(song["webpage_url"], 0),
            }
            for song in preferred_songs_data
        ]
    }
    music_genres, music_mood, music_description = await analyze_users_music(
        ai_input
    )
    return music_genres, music_mood, music_description, music_stats


def get_preferred_songs(user, count=50):
    songs_raw = {}
    for playlist in user.playlists.keys():
        songs_raw.update(user.playlists[playlist])
    songs_raw.update(user.favlist)
    songs = []
    for song in songs_raw:
        songs.append({
            "title": songs_raw[song],
            "webpage_url": song,
        })
    all_song_rating_records = user.song_ratings
    ratings = {
        song["webpage_url"]: all_song_rating_records.get(
            song["webpage_url"], 0
        )
        for song in songs
    }
    selected_urls = sorted(
        ratings,
        key=lambda url: (-ratings[url], url)
    )[:count]
    return selected_urls
