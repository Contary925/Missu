from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class CommandDefinition:
    """Metadata and handler for a Missu command."""

    name: str
    handler: Callable[..., Any]
    description: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)
    slash_enabled: bool = False
    guild_only: bool = False
    default_permissions: int | None = None
    required_permissions: tuple[str, ...] = field(default_factory=tuple)


class CommandRegistry:
    """Stores command definitions and resolves command aliases."""

    def __init__(self) -> None:
        self._commands: dict[str, CommandDefinition] = {}
        self._aliases: dict[str, str] = {}

    @staticmethod
    def normalize(name: str) -> str:
        return " ".join(name.casefold().split())

    def register(self, definition: CommandDefinition) -> None:
        name = self.normalize(definition.name)
        if not name:
            raise ValueError("Command name cannot be empty")
        if name in self._commands or name in self._aliases:
            raise ValueError(f"Command already registered: {name}")

        normalized_aliases = [self.normalize(alias) for alias in definition.aliases]
        if any(not alias for alias in normalized_aliases):
            raise ValueError("Command alias cannot be empty")
        if len(set(normalized_aliases)) != len(normalized_aliases):
            raise ValueError(f"Duplicate aliases for command: {name}")
        for alias in normalized_aliases:
            if alias in self._commands or alias in self._aliases or alias == name:
                raise ValueError(f"Command alias already registered: {alias}")

        self._commands[name] = definition
        for alias in normalized_aliases:
            self._aliases[alias] = name

    def register_alias(self, alias: str, target: str) -> None:
        alias_name = self.normalize(alias)
        target_name = self.normalize(target)
        if not alias_name:
            raise ValueError("Command alias cannot be empty")
        if target_name not in self._commands:
            raise ValueError(f"Alias target is not registered: {target_name}")
        if alias_name in self._commands or alias_name in self._aliases:
            raise ValueError(f"Command alias already registered: {alias_name}")
        self._aliases[alias_name] = target_name

    def resolve_name(self, name: str) -> str | None:
        normalized = self.normalize(name)
        target = self._aliases.get(normalized, normalized)
        return target if target in self._commands else None

    def resolve(self, name: str) -> CommandDefinition | None:
        resolved_name = self.resolve_name(name)
        return self._commands.get(resolved_name) if resolved_name else None

    def get(self, name: str) -> CommandDefinition | None:
        """Get a definition by its canonical name, without alias expansion."""
        return self._commands.get(self.normalize(name))

    def __contains__(self, name: str) -> bool:
        return self.resolve(name) is not None

    def __iter__(self):
        return iter(self._commands.values())

    def __len__(self) -> int:
        return len(self._commands)

    @classmethod
    def from_mapping(
        cls,
        commands: Mapping[str, Callable[..., Any]],
        aliases: Mapping[str, str] | None = None,
        metadata: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> "CommandRegistry":
        registry = cls()
        metadata = metadata or {}
        unknown_commands = set(metadata) - set(commands)
        if unknown_commands:
            raise ValueError(
                "Metadata references unknown commands: "
                + ", ".join(sorted(unknown_commands))
            )

        for name, handler in commands.items():
            registry.register(CommandDefinition(
                name=name,
                handler=handler,
                **metadata.get(name, {}),
            ))
        for alias, target in (aliases or {}).items():
            if cls.normalize(alias) == cls.normalize(target):
                if registry.get(target) is None:
                    raise ValueError(f"Alias target is not registered: {cls.normalize(target)}")
                continue
            registry.register_alias(alias, target)
        return registry
