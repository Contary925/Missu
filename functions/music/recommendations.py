from classes.user import User
import math
import random

def get_recommendations_for_songs(raw_songs, userID):
    songs = retrieve_urls(dedup(raw_songs))
    print(f"Retrieved {len(songs)} urls after deduplication.")
    all_song_rating_records = User(userID).song_ratings
    ratings = {}
    for song in songs:
        ratings[song] = all_song_rating_records.get(song, 0)
    weights = calculate_weights_from_ratings(ratings)
    selected = weighted_sample_without_replacement(weights, 10)
    main, reserve = split_seeds(selected, ratings)
    for song in main:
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

def calculate_weights_from_ratings(ratings):
    if not ratings:
        return {}
    # Controls how strongly ratings affect selection.
    temperature = 30.0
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