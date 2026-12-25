def get_recommendations_for_songs(songs):
    songs = dedup(songs)
    for song in songs:
        print(song)
    return []

def dedup(songs):
    res=[]
    for song in songs:
        if song['webpage_url'] not in res:
            res.append(song['webpage_url'])
    return res