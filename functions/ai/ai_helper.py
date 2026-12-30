WHITELIST = [
    # Main project documentation: overview of Missu's features,
    # supported commands, installation, configuration and user-facing behavior.
    "README.md",

    # Central command registry and dispatcher.
    # Use this file to resolve command names, aliases, argument routing,
    # and identify which handler implements a particular command.
    "functions/call_function.py",

    # English user help.
    # Contains command descriptions, syntax, examples and explanations
    # of available features. Prefer this for English-language help questions.
    "functions/help.py",

    # Russian user help.
    # Russian command descriptions, aliases, syntax, examples and feature
    # explanations. Prefer this for Russian-language help questions.
    "functions/help_ru.py",

    # Main music subsystem.
    # Contains playback commands, queue operations, play routing,
    # recommendation/random-play entry points and playback-related logic.
    # Consult this when a question concerns actual music command behavior.
    "functions/music/music.py",

    # Playlist subsystem.
    # Handles playlist creation, deletion, editing, playback, sharing,
    # visibility and default-playlist behavior.
    # Consult this for playlist commands and their argument syntax.
    "functions/music/playlists.py",

    # Music selection and recommendation algorithms.
    # Contains weighted selection based on user ratings, random track
    # selection, YouTube Music radio retrieval, recommendation filtering
    # and fallback logic. Consult this for questions about how tracks
    # are selected, ranked or excluded.
    "functions/music/recommendations/recommendations.py",
]

