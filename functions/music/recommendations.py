from classes.user import User

def get_recommendations_for_songs(raw_songs, userID):
    songs = retrieve_urls(dedup(raw_songs))
    print(f"Retrieved {len(songs)} urls after deduplication.")
    all_song_rating_records = User(userID).song_ratings
    ratings = {}
    for song in songs:
        ratings[song] = all_song_rating_records.get(song, 0)
    for song in songs:
        print(f"{song} - {ratings[song]}")
    return []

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