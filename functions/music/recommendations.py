async def get_recommendations_for_songs(songs):
    for song in songs:
        print(song["url"])
    return []