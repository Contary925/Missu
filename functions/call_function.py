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
    "perms_set": perms_set,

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
    "alias_add": alias_add,
    "alias_remove": alias_remove,
    "alias_list": alias_list,

    # GIFs
    "gif": gif,
    "gif_add": gif_add,
    "gif_remove": gif_remove,
    "gif_list": gif_list,

    # Reactions
    "react": react,
    "react_add": react_add,
    "react_remove": react_remove,
    "react_list": react_list,
    "react_listall": react_listall,

    # Automatic replies
    "reply": reply,
    "reply_add": reply_add,
    "reply_remove": reply_remove,
    "reply_list": reply_list,
    "reply_listall": reply_listall,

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
    "play_favlist": play_favlist,
    "playlist": playlist,
    "playlist default": playlist_default,
    "link": get_link,
    "now_playing": now_playing,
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
    "help_alias": help_alias,
    "help_interactions": help_interactions,
    "help_gifs": help_gifs,
    "help_react": help_react,
    "help_reactions": help_react,
    "help_reply": help_reply,
    "help_music": help_music,
    "help_favlist": help_favlist,
    "help_playlists": help_playlists,
    "help_lyrics": help_lyrics,
    "help_ai": help_ai,
    "help_misc": help_misc,
    "help_admin": help_admin,
    "help_commandalias": help_commandalias,
    "help_pos": help_pos,
    "help_emoji": help_emoji,
    "help_recommendations": help_recommendations,

    # Russian help
    "help_ru": help_ru,
    "help_ru_music": help_ru_music,
    "help_ru_favlist": help_ru_favlist,
    "help_ru_playlists": help_ru_playlists,
    "help_ru_lyrics": help_ru_lyrics,
    "help_ru_ai": help_ru_ai,
    "help_ru_react": help_ru_react,
    "help_ru_reply": help_ru_reply,
    "help_ru_misc": help_ru_misc,
    "help_ru_admin": help_ru_admin,
    "help_ru_alias": help_ru_alias,
    "help_ru_interactions": help_ru_interactions,
    "help_ru_gifs": help_ru_gifs,
    "help_ru_commandalias": help_ru_commandalias,
    "help_ru_pos": help_ru_pos,
    "help_ru_emoji": help_ru_emoji,
    "help_ru_recommendations": help_ru_recommendations,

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
    "gif_адд": "gif_add",
    "gif_удалить": "gif_remove",
    "gif_убрать": "gif_remove",
    "gif_ремув": "gif_remove",
    "gif_лист": "gif_list",
    "gif_список": "gif_list",

    # Command aliases
    "reaction": "react",
    "next": "skip",
    "playfav": "play_favlist",
    "ф": "f",
    "pl": "playlist",
    "pld": "playlist default",
    "np": "now_playing",
    "нп": "now_playing",
    "чтоиграет": "now_playing",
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
    "хелп": "help_ru",
    "помощь": "help_ru",
    "справка": "help_ru",

    # Legacy Russian help aliases
    "help_ru_музыка": "help_ru_music",
    "help_ru_фавлист": "help_ru_favlist",
    "help_ru_плейлисты": "help_ru_playlists",
    "help_ru_текст": "help_ru_lyrics",
    "help_ru_ии": "help_ru_ai",
    "help_ru_реакции": "help_ru_react",
    "help_ru_ответы": "help_ru_reply",
    "help_ru_разное": "help_ru_misc",
    "help_ru_админ": "help_ru_admin",
    "help_ru_алиасы": "help_ru_alias",
    "help_ru_взаимодействия": "help_ru_interactions",
    "help_ru_гиф": "help_ru_gifs",
    "help_ru_коммандалиасы": "help_ru_commandalias",
    "help_ru_командные_алиасы": "help_ru_commandalias",
    "help_ru_пос": "help_ru_pos",
    "help_ru_путь_стали": "help_ru_pos",
    "help_ru_стики": "help_ru_emoji",
    "help_ru_стикеры": "help_ru_emoji",
    "help_ru_эмоджи": "help_ru_emoji",
    "help_ru_эмодзи": "help_ru_emoji",
    "help_ru_рекомендации": "help_ru_recommendations",

    # Miscellaneous
    "пинг": "ping",
}


def _normalize_command(value: str) -> str:
    return " ".join(value.casefold().split())


def _resolve_registry_key(candidate: str) -> str | None:
    """Resolve a phrase against aliases and canonical/legacy registry keys."""
    alias_key = candidate if candidate in function_alias else candidate.replace(" ", "_")
    target = function_alias.get(alias_key, candidate)
    target = _normalize_command(target)

    if target in function_map:
        return target

    legacy_key = target.replace(" ", "_")
    if legacy_key in function_map:
        return legacy_key

    return None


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
        alias_key = candidate if candidate in function_alias else candidate.replace(" ", "_")
        alias_target = function_alias.get(alias_key)
        if alias_target and tail:
            expanded = _resolve_registry_key(_normalize_command(f"{alias_target} {tail}"))
            if expanded is not None:
                expanded_words = list(re.finditer(r"\\S+", f"{alias_target} {tail}"))
                matched_end = expanded_words[-1].end() if expanded_words else 0
                return expanded, ""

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
