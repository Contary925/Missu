"""Build Discord application commands from Missu's shared command registry."""

import inspect
import keyword

import discord
from discord import app_commands

from classes.user import User

from functions.call_function import COMMAND_REGISTRY, dispatch_interaction


_OPTION_TYPES = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "user": discord.User,
    "channel": discord.abc.GuildChannel,
    "role": discord.Role,
    "mentionable": discord.abc.Snowflake,
    "attachment": discord.Attachment,
}


def _parameter_name(option):
    """Return a valid Python parameter name for a Discord option."""
    return f"{option.name}_scope" if keyword.iskeyword(option.name) else option.name


def _option_parameter(option):
    annotation = _OPTION_TYPES[option.option_type]
    default = inspect.Parameter.empty if option.required else None
    return inspect.Parameter(
        _parameter_name(option),
        inspect.Parameter.KEYWORD_ONLY,
        default=default,
        annotation=annotation,
    )


def _make_callback(definition):
    async def callback(interaction, **kwargs):
        options = {key: value for key, value in kwargs.items() if value is not None}
        if "global_scope" in options:
            options["global"] = options.pop("global_scope")
        await dispatch_interaction(
            interaction,
            definition.name,
            client=interaction.client,
            options=options,
        )

    parameters = [
        inspect.Parameter(
            "interaction",
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            annotation=discord.Interaction,
        )
    ]
    parameters.extend(_option_parameter(option) for option in definition.options)
    callback.__signature__ = inspect.Signature(parameters)
    callback.__annotations__ = {
        "interaction": discord.Interaction,
        **{_parameter_name(option): _OPTION_TYPES[option.option_type] for option in definition.options},
    }
    callback.__name__ = "slash_" + definition.name.replace(" ", "_")
    return callback


def _make_autocomplete(definition, option):
    """Create command-specific autocomplete suggestions."""
    async def autocomplete(interaction, current):
        current_folded = current.casefold()

        if definition.name == "play" and option.name == "query":
            if "np".startswith(current_folded):
                return [
                    app_commands.Choice(
                        name="np — Add currently playing song",
                        value="np",
                    )
                ]
            return []

        if definition.name == "play recommendations" and option.name == "playlists":
            user = User(interaction.user.id)
            parts = [part.strip() for part in current.split(",")]
            selected = [part for part in parts[:-1] if part]
            prefix = ", ".join(selected)
            fragment = parts[-1].casefold()
            names = ["favlist", *user.playlists.keys()]
            choices = []
            for name in names:
                if name in selected or fragment not in name.casefold():
                    continue
                value = (prefix + ", " if prefix else "") + name
                choices.append(app_commands.Choice(name=name[:100], value=value[:100]))
            return choices[:25]

        if definition.name == "play everything" and option.name == "excluded":
            user = User(interaction.user.id)
            parts = [part.strip() for part in current.split(",")]
            selected = [part for part in parts[:-1] if part]
            prefix = ", ".join(selected)
            fragment = parts[-1].casefold()
            names = ["favlist", *user.playlists.keys()]
            choices = []
            for name in names:
                if name in selected or fragment not in name.casefold():
                    continue
                value = (prefix + ", " if prefix else "") + name
                choices.append(app_commands.Choice(name=name[:100], value=value[:100]))
            return choices[:25]

        if definition.name == "favlist" and option.name == "query":
            # np is meaningful only for the Add song action.
            if getattr(interaction.namespace, "action", None) != "add":
                return []
            if "np".startswith(current_folded):
                return [
                    app_commands.Choice(
                        name="np — Add currently playing song",
                        value="np",
                    )
                ]

        if definition.name == "playlist merge" and option.name in {"name1", "name2"}:
            user = User(interaction.user.id)
            return [
                app_commands.Choice(name=name[:100], value=name[:100])
                for name in user.playlists
                if current_folded in name.casefold()
            ][:25]

        playlist_name_options = {
            "playlist set default", "playlist delete", "playlist play",
            "playlist push", "playlist pin", "playlist show",
            "playlist add", "playlist remove", "playlist copy",
        }
        if definition.name in playlist_name_options and option.name == "name":
            user = User(interaction.user.id)
            choices = []
            default_name = user.default_playlist
            if (
                definition.name in {"playlist play", "playlist push", "playlist pin"}
                and default_name
                and default_name in user.playlists
                and "default".startswith(current_folded)
            ):
                choices.append(app_commands.Choice(name=f"default — {default_name}"[:100], value=default_name[:100]))
            for playlist_name in user.playlists:
                if current_folded in playlist_name.casefold() and playlist_name != default_name:
                    choices.append(app_commands.Choice(name=playlist_name[:100], value=playlist_name[:100]))
            return choices[:25]

        if definition.name == "playlist merge" and option.name in {"name1", "name2"}:
            user = User(interaction.user.id)
            selected = getattr(interaction.namespace, "name1" if option.name == "name2" else "name2", None)
            return [
                app_commands.Choice(name=name[:100], value=name[:100])
                for name in user.playlists
                if name != selected and current_folded in name.casefold()
            ][:25]

        if definition.name == "playlist play many" and option.name == "names":
            user = User(interaction.user.id)
            parts = [part.strip() for part in current.split(",")]
            selected = [part for part in parts[:-1] if part]
            prefix = ", ".join(selected)
            fragment = parts[-1].casefold()
            names = ["favlist", *user.playlists.keys()]
            return [
                app_commands.Choice(
                    name=name[:100],
                    value=((prefix + ", ") if prefix else "") + name,
                )
                for name in names
                if name not in selected and fragment in name.casefold()
            ][:25]

        if definition.name == "playlist add" and option.name == "query":
            if "np".startswith(current_folded):
                return [app_commands.Choice(name="np — Add currently playing song", value="np")]

        if definition.name == "playlist browse" and option.name == "name":
            user = User(interaction.user.id)
            return [
                app_commands.Choice(name=name[:100], value=name[:100])
                for name in user.playlists
                if current_folded in name.casefold()
            ][:25]

        return []

    return autocomplete


def _make_command(definition):
    options = definition.options
    callback = _make_callback(definition)
    command = app_commands.Command(
        name=definition.slash_path[-1],
        description=definition.description or f"Missu {definition.name} command",
        callback=callback,
    )

    for option, parameter in zip(options, command._params.values()):
        parameter.description = option.description
        if option.min_value is not None:
            parameter.min_value = option.min_value
        if option.max_value is not None:
            parameter.max_value = option.max_value
        if option.choices:
            parameter.choices = [
                app_commands.Choice(name=choice.name, value=choice.value)
                for choice in option.choices
            ]

    for option in options:
        if option.autocomplete:
            command.autocomplete(option.name)(
                _make_autocomplete(definition, option)
            )


    if definition.required_permissions:
        permissions = discord.Permissions.none()
        for permission in definition.required_permissions:
            if hasattr(permissions, permission):
                setattr(permissions, permission, True)
        command.default_permissions = permissions

    return command


def build_command_tree(client):
    """Attach every Slash-enabled registry definition to the client's tree."""
    tree = app_commands.CommandTree(client)
    groups = {}

    for definition in COMMAND_REGISTRY:
        if not definition.slash_enabled:
            continue
        if not definition.slash_path:
            raise ValueError(f"Slash command has no path: {definition.name}")

        path = definition.slash_path
        if len(path) == 1:
            tree.add_command(_make_command(definition))
            continue

        parent = None
        for depth, group_name in enumerate(path[:-1]):
            key = path[: depth + 1]
            group = groups.get(key)
            if group is None:
                group = app_commands.Group(
                    name=group_name,
                    description=f"{group_name.replace('-', ' ').title()} commands",
                )
                groups[key] = group
                if parent is None:
                    tree.add_command(group)
                else:
                    parent.add_command(group)
            parent = group

        parent.add_command(_make_command(definition))

    return tree
