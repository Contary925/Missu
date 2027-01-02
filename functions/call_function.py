from collections.abc import Callable
import inspect
import re

from functions.ping import ping
from functions.tutorial import tutorial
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
    like, dislike, play_recommendations_command, play_random_command,
    play_everything_command,
)
from classes.guild import Guild
from functions.music.server_voice_settings import toggle_voice_silent, change_voice_volume
from functions.press_F import press_F
from functions.music.playlists import (
    playlist, playlist_default, merge_playlists,
    playlist_create_command, playlist_set_default_command, playlist_rename_command,
    playlist_add_command, playlist_remove_command, playlist_delete_command,
    playlist_play_command, playlist_play_many_command,
    playlist_push_command, playlist_pin_command,
    playlist_show_command, playlist_show_all_command,
    playlist_visibility_command, playlist_browse_command, playlist_copy_command,
)
from functions.music.find_lyrics import find_lyrics
from functions.music.get_link import get_link
from functions.ai.ai_mode import ai_mode, ai_help, ai_deep
from functions.reboot import reboot
from functions.gamba import choose
from functions.full_command_alias import full_command_alias
from functions.emojis.emojis import emoji
from PoS.pos import pos
from functions.profile.build_profile import build_profile
from functions.commands import CommandRegistry, InteractionResponseAdapter, LegacyInteractionMessage
from functions.commands.definitions import COMMAND_METADATA


# Registry keys and aliases use normalized, space-separated command phrases.
function_map: dict[str, Callable] = {
    # General
    "ping": ping,
    "tutorial": tutorial,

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
    "play recommendations": play_recommendations_command,
    "play random": play_random_command,
    "play everything": play_everything_command,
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
    "playlist create": playlist_create_command,
    "playlist set default": playlist_set_default_command,
    "playlist add": playlist_add_command,
    "playlist remove": playlist_remove_command,
    "playlist delete": playlist_delete_command,
    "playlist rename": playlist_rename_command,
    "playlist play": playlist_play_command,
    "playlist play many": playlist_play_many_command,
    "playlist push": playlist_push_command,
    "playlist pin": playlist_pin_command,
    "playlist show": playlist_show_command,
    "playlist showall": playlist_show_all_command,
    "playlist visibility": playlist_visibility_command,
    "playlist browse": playlist_browse_command,
    "playlist copy": playlist_copy_command,
    "playlist merge": merge_playlists,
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
    "ai help": ai_help,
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
    "help profile": help_profile,

    # Russian help: keep category names in the language users actually type.
    "help ru": help_ru,
    "help ru музыка": help_ru_music,
    "help ru фавлист": help_ru_favlist,
    "help ru плейлисты": help_ru_playlists,
    "help ru текст": help_ru_lyrics,
    "help ru ии": help_ru_ai,
    "help ru реакции": help_ru_react,
    "help ru ответы": help_ru_reply,
    "help ru разное": help_ru_misc,
    "help ru админ": help_ru_admin,
    "help ru алиасы": help_ru_alias,
    "help ru взаимодействия": help_ru_interactions,
    "help ru гиф": help_ru_gifs,
    "help ru командные алиасы": help_ru_commandalias,
    "help ru пос": help_ru_pos,
    "help ru путь стали": help_ru_pos,
    "help ru стики": help_ru_emoji,
    "help ru стикеры": help_ru_emoji,
    "help ru эмоджи": help_ru_emoji,
    "help ru эмодзи": help_ru_emoji,
    "help ru рекомендации": help_ru_recommendations,
    "help ru профиль": help_ru_profile,

    # Full command aliases
    "commandalias": full_command_alias,

    # Path of Steel RPG
    "pos": pos,

    # Profile
    "profile": build_profile,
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
    "профиль": "profile",

    # Russian help entry points
    "хелп": "help ru",
    "помощь": "help ru",
    "справка": "help ru",

    # Miscellaneous
    "пинг": "ping",
}


# Keep the legacy alias mapping while making the registry its resolver.
COMMAND_REGISTRY = CommandRegistry.from_mapping(
    function_map,
    function_alias,
    COMMAND_METADATA,
)


def _normalize_command(value: str) -> str:
    return CommandRegistry.normalize(value)


def _resolve_registry_key(candidate: str) -> str | None:
    """Resolve a normalized command phrase using exact, space-separated keys."""
    return COMMAND_REGISTRY.resolve_name(candidate)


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

        # Expand a root alias (e.g. "помощь" -> "help ru") and
        # match the complete localized command without re-entering the resolver.
        alias_target = function_alias.get(candidate)
        if alias_target and tail:
            expanded_content = f"{alias_target} {tail}"
            expanded_words = list(re.finditer(r"\S+", expanded_content))
            # Only search for commands extending the alias target itself.
            # Shorter prefixes (e.g. "playlist" inside "playlist default")
            # must not shadow the alias; the alias is resolved below.
            alias_word_count = len(re.findall(r"\S+", alias_target))
            for expanded_count in range(len(expanded_words), alias_word_count, -1):
                expanded_end = expanded_words[expanded_count - 1].end()
                expanded_candidate = expanded_content[:expanded_end]
                expanded_command = _resolve_registry_key(expanded_candidate)
                if expanded_command is not None:
                    return expanded_command, expanded_content[expanded_end:].lstrip()

        command = _resolve_registry_key(candidate)
        if command is not None:
            return command, tail

    return None, content


async def dispatch_command(client, message, command, content="", handler_options=None):
    """Invoke a command that has already been resolved."""
    definition = COMMAND_REGISTRY.get(command)
    if definition is None:
        return 0
    func = definition.handler

    args = {
        "client": client,
        "message": message,
        "content": content,
        "args": content,
        **(handler_options or {}),
    }
    accepted_args = {
        name: args[name]
        for name in inspect.signature(func).parameters
        if name in args
    }

    await func(**accepted_args)
    return 1


def build_legacy_content(command, options):
    """Translate typed Slash options into the existing handler argument string."""
    command = COMMAND_REGISTRY.resolve_name(command) or command
    options = options or {}

    if command == "tutorial":
        return str(options.get("section") or "").strip()

    if command == "profile":
        action = str(options.get("action") or "view").strip()
        return "refresh" if action == "refresh" else ""

    if command == "play":
        content = str(options.get("query") or "").strip()
        if options.get("select"):
            limit = options.get("select_limit", 5)
            content = f"{content} -select {limit}".strip()
        return content

    if command == "play recommendations":
        return str(options.get("playlists") or "").strip()

    if command == "play everything":
        return str(options.get("excluded") or "").strip()

    if command == "play random":
        return ""

    if command == "volume":
        value = options.get("value")
        return "" if value is None else str(value)

    if command in {"link", "lyrics"}:
        return str(options.get("query") or "").strip()

    if command == "ai":
        action = str(options.get("action") or "ask").strip()
        query = str(options.get("query") or "").strip()
        return f"{action} {query}".strip()

    if command == "ai help":
        return str(options.get("query") or "").strip()

    if command == "deepseek":
        return str(options.get("query") or "").strip()

    if command == "f":
        return str(options.get("subject") or "").strip()

    if command == "ping":
        target = str(options.get("target") or "").strip()
        success_message = str(options.get("success_message") or "").strip()
        return f"{target} {success_message}".strip()

    if command in {"push", "pin"}:
        return str(options.get("target") or "").strip()

    if command == "playnum":
        return str(options.get("index") or "").strip()

    if command == "favlist":
        action = str(options.get("action") or "view")
        query = str(options.get("query") or "").strip()
        user = options.get("user")
        if action in {"add", "remove"}:
            return f"{action} {query}".strip()
        if action == "browse":
            user_id = getattr(user, "id", user)
            return f"browse <@{user_id}>" if user_id is not None else "browse"
        return "" if action == "view" else action

    if command == "repeat":
        count = options.get("count")
        return "" if count is None else str(count)

    if command == "play favlist":
        return ""

    if command == "unpin":
        return str(options.get("index") or "").strip()

    if command == "queue":
        index = options.get("remove")
        return "" if index is None else f"remove {index}"

    if command in {"push", "pin"}:
        return str(options.get("target") or "").strip()

    if command == "playnum":
        return str(options.get("index") or "").strip()

    if command == "favlist":
        action = str(options.get("action") or "view")
        return "" if action == "view" else action

    if command == "repeat":
        count = options.get("count")
        return "" if count is None else str(count)

    if command == "unpin":
        return str(options.get("index") or "").strip()

    if command in {"hug", "kiss", "bite", "pat", "spank", "bonk"}:
        user = options.get("user")
        user_id = getattr(user, "id", user)
        return f"<@{user_id}>" if user_id is not None else ""

    if command == "playlist create":
        return str(options.get("name") or "").strip()

    if command == "playlist set default":
        return str(options.get("name") or "").strip()

    if command in {"playlist add", "playlist remove"}:
        name = str(options.get("name") or "").strip()
        query = str(options.get("query") or "").strip()
        return f"{name} {query}".strip()

    if command == "playlist rename":
        name = str(options.get("name") or "").strip()
        new_name = str(options.get("new_name") or "").strip()
        return f"{name} as {new_name}"

    if command in {"playlist delete", "playlist play", "playlist push", "playlist pin", "playlist show"}:
        return str(options.get("name") or "").strip()

    if command == "playlist play many":
        return str(options.get("names") or "").strip()

    if command == "playlist visibility":
        return str(options.get("value") or "").strip()

    if command == "playlist browse":
        user = options.get("user")
        user_id = getattr(user, "id", user)
        name = str(options.get("name") or "").strip()
        mention = f"<@{user_id}>" if user_id is not None else ""
        return f"browse {mention}{'=' + name if name else ''}".strip()

    if command == "playlist copy":
        user = options.get("user")
        user_id = getattr(user, "id", user)
        name = str(options.get("name") or "").strip()
        new_name = str(options.get("new_name") or "").strip()
        alias = f" AS {new_name}" if new_name else ""
        return f"copy <@{user_id}> = {name}{alias}".strip()

    if command == "playlist showall":
        return ""

    if command == "playlist":
        action = str(options.get("action") or "").strip()
        name = str(options.get("name") or "").strip()
        value = str(options.get("value") or "").strip()
        user = options.get("user")
        user_id = getattr(user, "id", user)
        new_name = str(options.get("new_name") or "").strip()
        if action == "set-default":
            return f"set default {name}".strip()
        if action in {"create", "delete", "show"}:
            return f"{action} {name}".strip()
        if action in {"add", "remove"}:
            return f"{action} {name} {value}".strip()
        if action in {"play", "push", "pin"}:
            return f"{action} {name}".strip()
        if action == "play-many":
            return f"play many {name}".strip()
        if action == "show-all":
            return "showall"
        if action == "visibility":
            return f"visibility {value}".strip()
        if action == "browse":
            mention = f"<@{user_id}>" if user_id is not None else ""
            return f"browse {mention}{'=' + name if name else ''}".strip()
        if action == "copy":
            mention = f"<@{user_id}>" if user_id is not None else ""
            copy_target = f"{name} AS {new_name}" if new_name else name
            return f"copy {mention} = {copy_target}".strip()
        return ""

    if command == "playlist merge":
        name1 = str(options.get("name1") or "").strip()
        name2 = str(options.get("name2") or "").strip()
        new_name = str(options.get("new_name") or "").strip()
        delete_sources = bool(options.get("delete_sources", False))
        suffix = " --delete-sources" if delete_sources else ""
        return f"{name1}, {name2} as {new_name}{suffix}"

    if command == "playlist default":
        name = str(options.get("set_name") or "").strip()
        return f"set {name}".strip() if name else "play"

    if command in {"emoji", "sticker"}:
        action = str(options.get("action") or "").strip()
        value = str(options.get("value") or "").strip()
        server_wide = options.get("server_wide", False)
        if server_wide:
            return f"{action} all {value}".strip()
        return f"{action} {value}".strip()

    if command == "pos":
        action = str(options.get("action") or "play").strip()
        return "" if action == "play" else action

    if command == "choose":
        action = str(options.get("action") or "").strip()
        list_name = str(options.get("list_name") or "").strip()
        items = str(options.get("items") or "").strip()
        if action == "create":
            return f"create {list_name} = {items}".strip()
        if action == "add":
            return f"add {list_name} {items}".strip()
        if action == "remove":
            return f"remove {list_name} {items}".strip()
        if action == "show":
            return "show"
        return items

    if command == "alias add":
        names = str(options.get("names") or "").strip()
        value = str(options.get("value") or "").strip()
        return f"{names}={value}"

    if command == "alias remove":
        return str(options.get("name") or "").strip()

    if command == "commandalias":
        action = str(options.get("action") or "view").strip()
        name = str(options.get("name") or "").strip()
        command_text = str(options.get("command") or "").strip()
        if action == "create":
            return f"create {name} = {command_text}".strip()
        if action == "delete":
            return f"delete {name}".strip()
        return "view"

    if command == "react add":
        text = str(options.get("text") or "").strip()
        emoji = str(options.get("emoji") or "").strip()
        global_reaction = options.get("global", False)
        return f"{text}={emoji}{' all' if global_reaction else ''}"

    if command == "react remove":
        text = str(options.get("text") or "").strip()
        return f"{text}{' all' if options.get('global', False) else ''}"

    if command == "reply add":
        text = str(options.get("text") or "").strip()
        response = str(options.get("response") or "").strip()
        global_reply = options.get("global", False)
        return f"{text}={response}{' all' if global_reply else ''}"

    if command == "reply remove":
        text = str(options.get("text") or "").strip()
        return f"{text}{' all' if options.get('global', False) else ''}"

    if command == "gif add":
        return f"{options.get('type', '')} {options.get('url', '')}".strip()

    if command == "gif remove":
        return f"{options.get('type', '')} {options.get('index', '')}".strip()

    if command == "gif list":
        return str(options.get("type") or "").strip()

    if command == "perms set":
        user = options.get("user")
        user_id = getattr(user, "id", user)
        access_level = str(options.get("access_level") or "").strip()
        return f"<@{user_id}> {access_level}"

    return ""


async def dispatch_interaction(interaction, command, content=None, client=None, options=None):
    """Invoke an existing handler through a Slash interaction facade.

    Typed Slash options are translated to the legacy content grammar before
    the unchanged handler is called. Explicit content remains supported for
    internal callers and tests.
    """
    definition = COMMAND_REGISTRY.get(command)
    if definition is None:
        return 0

    if content is None:
        content = build_legacy_content(command, options)

    if definition.guild_only and interaction.guild is None:
        await interaction.response.send_message(
            "Command only available in servers!",
            ephemeral=True,
        )
        return 0

    if definition.required_permissions:
        permissions = interaction.user.guild_permissions
        missing_permissions = [
            permission
            for permission in definition.required_permissions
            if not getattr(permissions, permission, False)
        ]
        if missing_permissions:
            if "manage_guild" in missing_permissions:
                error_message = (
                    "You need the Manage Server permission to change server settings."
                )
            else:
                error_message = "You don't have permission to use this command."
            await interaction.response.send_message(
                error_message,
                ephemeral=True,
            )
            return 0

    singleuser_music_commands = {
    "play", "play recommendations", "play random", "play everything",
    "stop", "skip", "queue", "shuffle", "pause", "resume",
    "push", "playnum", "favlist", "repeat", "play favlist",
    "pin", "unpin", "restart", "like", "dislike",
    "playlist", "playlist create", "playlist set default", "playlist add",
    "playlist remove", "playlist delete", "playlist rename", "playlist play", "playlist play many",
    "playlist push", "playlist pin", "playlist show", "playlist showall",
    "playlist visibility", "playlist browse", "playlist copy", "playlist merge",
    "playlist default", "link", "lyrics",
    }

    silent_music = (
        command in singleuser_music_commands
        and interaction.guild is not None
        and Guild(interaction.guild.id).get_voice_silent()
    )

    ephemeral_response = definition.ephemeral or silent_music

    if definition.defer or ephemeral_response:
        defer_options = {"thinking": True}
        if ephemeral_response:
            defer_options["ephemeral"] = True
        await interaction.response.defer(**defer_options)

    message_content = f"{command} {content}".strip()
    attachment = (options or {}).get("image")
    attachments = (attachment,) if attachment is not None else ()
    response_adapter = InteractionResponseAdapter(
        interaction,
        edit_deferred_response=definition.defer or ephemeral_response,
        ephemeral=ephemeral_response,
    )
    message = LegacyInteractionMessage(
        interaction,
        content=message_content,
        response=response_adapter,
        attachments=attachments,
    )
    handler_parameters = inspect.signature(definition.handler).parameters
    handler_options = {
        name: value
        for name, value in (options or {}).items()
        if name in handler_parameters
    }

    result = await dispatch_command(
        client or interaction.client,
        message,
        command,
        content,
        handler_options=handler_options,
    )

    if ephemeral_response and response_adapter.edit_deferred_response:
        # Some silent music handlers intentionally send no channel message.
        # Replace the deferred "thinking" state with a persistent private ack.
        await interaction.edit_original_response(content="Command completed.")

    return result


async def call_function(client, message, content):
    if not content.strip():
        return 0

    command, arguments = resolve_command(content)
    if command is None:
        return 0

    #print(f"Processing command: {command}")
    return await dispatch_command(client, message, command, arguments)
