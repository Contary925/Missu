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
    access_level: str | None = None


class CommandRegistry:
    """Stores command definitions under normalized command names."""

    def __init__(self) -> None:
        self._commands: dict[str, CommandDefinition] = {}

    @staticmethod
    def normalize(name: str) -> str:
        return " ".join(name.casefold().split())

    def register(self, definition: CommandDefinition) -> None:
        name = self.normalize(definition.name)
        if not name:
            raise ValueError("Command name cannot be empty")
        if name in self._commands:
            raise ValueError(f"Command already registered: {name}")
        self._commands[name] = definition

    def get(self, name: str) -> CommandDefinition | None:
        return self._commands.get(self.normalize(name))

    def __contains__(self, name: str) -> bool:
        return self.get(name) is not None

    def __iter__(self):
        return iter(self._commands.values())

    def __len__(self) -> int:
        return len(self._commands)

    @classmethod
    def from_mapping(
        cls,
        commands: Mapping[str, Callable[..., Any]],
    ) -> "CommandRegistry":
        registry = cls()
        for name, handler in commands.items():
            registry.register(CommandDefinition(name=name, handler=handler))
        return registry
