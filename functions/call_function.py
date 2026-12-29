from collections.abc import Callable
import inspect
import re

from functions.ping import ping
from functions.shutdown import shutdown
from functions.interactions import *
from functions.alias import *
from functions.help import *
from functions.help_ru import *
from functions.gifs import *
from auto_git_push import sync_to_github
from functions.perms import *
from functions.react import react, react_add, react_remove, react_list, react_listall
from functions.reply import reply, reply_add, reply_remove, reply_list, reply_listall
from functions.music.music import (
    play, stop, skip, queue, shuffle, pause, resume, push, playnum,
    favlist, repeat, play_favlist, now_playing, pin, unpin, restart,
    like, dislike,
)
from functions.music.server_voice_settings import toggle_voice_silent, change_voice_volume
from functions.press_F import press_F
from functions.music.playlists import playlist, playlist_default
from functions.music.find_lyrics import find_lyrics
from functions.music.get_link import get_link
from functions.ai_mode import ai_mode, ai_deep
from functions.reboot import reboot
from functions.gamba import choose
from functions.full_command_alias import full_command_alias
from functions.emojis.emojis import emoji
from PoS.pos import pos


# Registry keys retain their legacy spelling where that avoids needless
# changes to imports and handler names. The resolver also understands
# underscores as word separators when matching command names.
function_map: dict[str, Callable] = {
    # General
    "ping": ping,

    # Administration
    "shutdown": shutdown,
    "gitpush": sync_to_github,
    "reboot": reboot,
    "perms": perms,
    "perms set": perms_set,

    # Interactions
    "hug": hug,
    "kiss": kiss,
    "boop": boop,
    "bite": bite,
    "pat": pat,
    "spank": spank,
    "lick": lick,
    "bonk": bonk,

    # Personal aliases
    "alias": alias,
    "alias add": alias_add,
    "alias remove": alias_remove,
    "alias list": alias_list,

    # GIFs
    "gif": gif,
    "gif add": gif_add,
    "gif remove": gif_remove,
    "gif list": gif_list,

    # Reactions
    "react": react,
    "react add": react_add,
    "react remove": react_remove,
    "react list": react_list,
    "react listall": react_listall,

    # Automatic replies
    "reply": reply,
    "reply add": reply_add,
    "reply remove": reply_remove,
    "reply list": reply_list,
    "reply listall": reply_listall,

    # Music
    "play": play,
    "stop": stop,
    "skip": skip,
    "queue": queue,
    "shuffle": shuffle,
    "pause": pause,
    "resume": resume,
    "push": push,
    "playnum": playnum,
    "favlist": favlist,
    "repeat": repeat,
    "play favlist": play_favlist,
    "playlist": playlist,
    "playlist default": playlist_default,
    "link": get_link,
    "now playing": now_playing,
    "pin": pin,
    "unpin": unpin,
    "restart": restart,
    "silent": toggle_voice_silent,
    "volume": change_voice_volume,
    "like": like,
    "dislike": dislike,

    # AI and lyrics
    "ai": ai_mode,
    "deepseek": ai_deep,
    "lyrics": find_lyrics,

    # Emojis
    "emoji": emoji,
    "sticker": emoji,

    # Miscellaneous
    "f": press_F,
    "choose": choose,

    # English help
    "help": help,
    "help alias": help_alias,
    "help interactions": help_interactions,
    "help gifs": help_gifs,
    "help react": help_react,
    "help reactions": help_react,
    "help reply": help_reply,
    "help music": help_music,
    "help favlist": help_favlist,
    "help playlists": help_playlists,
    "help lyrics": help_lyrics,
    "help ai": help_ai,
    "help misc": help_misc,
    "help admin": help_admin,
    "help commandalias": help_commandalias,
    "help pos": help_pos,
    "help emoji": help_emoji,
    "help recommendations": help_recommendations,

    # Russian help
    "help ru": help_ru,
    "help ru music": help_ru_music,
    "help ru favlist": help_ru_favlist,
    "help ru playlists": help_ru_playlists,
    "help ru lyrics": help_ru_lyrics,
    "help ru ai": help_ru_ai,
    "help ru react": help_ru_react,
    "help ru reply": help_ru_reply,
    "help ru misc": help_ru_misc,
    "help ru admin": help_ru_admin,
    "help ru alias": help_ru_alias,
    "help ru interactions": help_ru_interactions,
    "help ru gifs": help_ru_gifs,
    "help ru commandalias": help_ru_commandalias,
    "help ru pos": help_ru_pos,
    "help ru emoji": help_ru_emoji,
    "help ru recommendations": help_ru_recommendations,

    # Full command aliases
    "commandalias": full_command_alias,

    # Path of Steel RPG
    "pos": pos,
}


function_alias: dict[str, str] = {
    # Interaction aliases
    "хаг": "hug",
    "цем": "kiss",
    "кисс": "kiss",
    "тык": "boop",
    "кусь": "bite",
    "ням": "bite",
    "pet": "pat",
    "пат": "pat",
    "бонк": "bonk",
    "боньк": "bonk",
    "спанк": "spank",
    "шпаньк": "spank",
    "лизь": "lick",

    # GIF aliases
    "гиф": "gif",
    "gif адд": "gif add",
    "gif удалить": "gif remove",
    "gif убрать": "gif remove",
    "gif ремув": "gif remove",
    "gif лист": "gif list",
    "gif список": "gif list",

    # Command aliases
    "reaction": "react",
    "next": "skip",
    "playfav": "play favlist",
    "ф": "f",
    "pl": "playlist",
    "pld": "playlist default",
    "np": "now playing",
    "нп": "now playing",
    "чтоиграет": "now playing",
    "пин": "pin",
    "рестарт": "restart",
    "громкость": "volume",
    "лайк": "like",
    "дизлайк": "dislike",
    "стик": "emoji",
    "стикер": "emoji",
    "эмоджи": "emoji",
    "эмодзи": "emoji",
    "ии": "ai",
    "дипсик": "deepseek",
    "deepseek": "deepseek",
    "текст": "lyrics",
    "ссылка": "link",
    "gamble": "choose",
    "gamba": "choose",

    # Russian help entry points
    "хелп": "help ru",
    "помощь": "help ru",
    "справка": "help ru",

    # Legacy Russian help aliases
    "help ru музыка": "help ru music",
    "help ru фавлист": "help ru favlist",
    "help ru плейлисты": "help ru playlists",
    "help ru текст": "help ru lyrics",
    "help ru ии": "help ru ai",
    "help ru реакции": "help ru react",
    "help ru ответы": "help ru reply",
    "help ru разное": "help ru misc",
    "help ru админ": "help ru admin",
    "help ru алиасы": "help ru alias",
    "help ru взаимодействия": "help ru interactions",
    "help ru гиф": "help ru gifs",
    "help ru коммандалиасы": "help ru commandalias",
    "help ru командные алиасы": "help ru commandalias",
    "help ru пос": "help ru pos",
    "help ru путь стали": "help ru pos",
    "help ru стики": "help ru emoji",
    "help ru стикеры": "help ru emoji",
    "help ru эмоджи": "help ru emoji",
    "help ru эмодзи": "help ru emoji",
    "help ru рекомендации": "help ru recommendations",

    # Miscellaneous
    "пинг": "ping",
}


def _normalize_command(value: str) -> str:
    return " ".join(value.casefold().split())


def _resolve_registry_key(candidate: str) -> str | None:
    """Resolve a normalized command phrase using exact, space-separated keys."""
    target = _normalize_command(function_alias.get(candidate, candidate))
    return target if target in function_map else None


def resolve_command(content: str) -> tuple[str | None, str]:
    """Return (registry_key, untouched_argument_tail) for the longest match."""
    content = content.lstrip()
    if not content:
        return None, content

    words = list(re.finditer(r"\S+", content))
    for word_count in range(len(words), 0, -1):
        end = words[word_count - 1].end()
        candidate = _normalize_command(content[:end])
        tail = content[end:].lstrip()

        # Expand prefix aliases before dispatching the alias root itself.
        # This lets "хелп музыка" resolve directly to "help_ru_music".
        alias_target = function_alias.get(candidate)
        if alias_target and tail:
            expanded_command, expanded_tail = resolve_command(f"{alias_target} {tail}")
            if expanded_command is not None and expanded_command != _resolve_registry_key(alias_target):
                return expanded_command, expanded_tail

        command = _resolve_registry_key(candidate)
        if command is not None:
            return command, tail

    return None, content


async def dispatch_command(client, message, command, content=""):
    """Invoke a command that has already been resolved."""
    func = function_map.get(command)
    if func is None:
        return 0

    args = {
        "client": client,
        "message": message,
        "content": content,
    }
    accepted_args = {
        name: args[name]
        for name in inspect.signature(func).parameters
        if name in args
    }

    await func(**accepted_args)
    return 1


async def call_function(client, message, content):
    if not content.strip():
        return 0

    command, arguments = resolve_command(content)
    if command is None:
        return 0

    print(f"Processing command: {command}")
    return await dispatch_command(client, message, command, arguments)
