"""Transport-neutral execution context and response adapters.

This module intentionally uses duck typing and has no discord.py dependency.
It is infrastructure for the future Slash adapter; legacy handlers are not
silently converted to this API by importing the module.
"""

import asyncio
from dataclasses import dataclass
from collections.abc import Mapping
from typing import Any


class MessageResponseAdapter:
    """Response operations backed by a legacy Discord message/channel."""

    def __init__(self, message: Any) -> None:
        self.message = message
        self.channel = message.channel

    async def send(self, content: str | None = None, **kwargs: Any) -> Any:
        return await self.channel.send(content, **kwargs)

    async def edit(self, message: Any, content: str | None = None, **kwargs: Any) -> Any:
        return await message.edit(content=content, **kwargs)

    async def delete(self, message: Any | None = None) -> None:
        await (message or self.message).delete()

    async def defer(self, **kwargs: Any) -> None:
        # Prefix commands do not have an acknowledgement deadline.
        return None

    async def followup(self, content: str | None = None, **kwargs: Any) -> Any:
        return await self.channel.send(content, **kwargs)


class InteractionResponseAdapter:
    """Response operations backed by a discord.py Interaction-like object."""

    @staticmethod
    async def _delete_later(message: Any, delay: float) -> None:
        if message is None:
            return

        async def delete_after_delay() -> None:
            await asyncio.sleep(delay)
            try:
                await message.delete()
            except Exception:
                # The message may already have been deleted or become inaccessible.
                pass

        asyncio.create_task(delete_after_delay())

    async def _send_with_delete_after(self, send, content, kwargs):
        delete_after = kwargs.pop("delete_after", None)
        message = await send(content, **kwargs)
        if delete_after is not None:
            await self._delete_later(message, float(delete_after))
        return message

    def __init__(
        self, interaction: Any, edit_deferred_response: bool = False, ephemeral: bool = False,
    ) -> None:
        self.interaction = interaction
        self.edit_deferred_response = edit_deferred_response
        self.ephemeral = ephemeral

    async def send(self, content: str | None = None, **kwargs: Any) -> Any:
        response = self.interaction.response
        if response.is_done():
            if self.edit_deferred_response:
                self.edit_deferred_response = False
                return await self.interaction.edit_original_response(
                    content=content, **kwargs
                )
            if self.ephemeral:
                kwargs.setdefault("ephemeral", True)
            return await self._send_with_delete_after(
                self.interaction.followup.send, content, kwargs
            )

        delete_after = kwargs.pop("delete_after", None)
        await response.send_message(content, **kwargs)
        # Return a message object to preserve the useful send() contract.
        message = await self.interaction.original_response()
        if delete_after is not None:
            await self._delete_later(message, float(delete_after))
        return message

    async def edit(self, message: Any = None, content: str | None = None, **kwargs: Any) -> Any:
        if message is None:
            return await self.interaction.edit_original_response(
                content=content, **kwargs
            )
        return await message.edit(content=content, **kwargs)

    async def delete(self, message: Any | None = None) -> None:
        if message is None:
            await self.interaction.delete_original_response()
        else:
            await message.delete()

    async def defer(self, **kwargs: Any) -> None:
        if not self.interaction.response.is_done():
            await self.interaction.response.defer(**kwargs)

    async def followup(self, content: str | None = None, **kwargs: Any) -> Any:
        if self.ephemeral:
            kwargs.setdefault("ephemeral", True)
        return await self.interaction.followup.send(content, **kwargs)


@dataclass(slots=True)
class ExecutionContext:
    """Common command context independent of the invocation transport."""

    client: Any
    author: Any
    guild: Any
    channel: Any
    attachments: tuple[Any, ...]
    response: MessageResponseAdapter | InteractionResponseAdapter
    source: str
    raw: Any
    options: Mapping[str, Any]

    @classmethod
    def from_message(
        cls, client: Any, message: Any, options: Mapping[str, Any] | None = None
    ) -> "ExecutionContext":
        return cls(
            client=client,
            author=message.author,
            guild=message.guild,
            channel=message.channel,
            attachments=tuple(message.attachments),
            response=MessageResponseAdapter(message),
            source="prefix",
            raw=message,
            options=options or {},
        )

    @classmethod
    def from_interaction(
        cls, interaction: Any, options: Mapping[str, Any] | None = None
    ) -> "ExecutionContext":
        return cls(
            client=interaction.client,
            author=interaction.user,
            guild=interaction.guild,
            channel=interaction.channel,
            attachments=tuple(
                attachment
                for attachment in getattr(interaction, "attachments", ())
            ),
            response=InteractionResponseAdapter(interaction),
            source="slash",
            raw=interaction,
            options=options or {},
        )

    @property
    def is_guild_context(self) -> bool:
        return self.guild is not None

    async def send(self, content: str | None = None, **kwargs: Any) -> Any:
        return await self.response.send(content, **kwargs)

    async def defer(self, **kwargs: Any) -> None:
        await self.response.defer(**kwargs)

    async def followup(self, content: str | None = None, **kwargs: Any) -> Any:
        return await self.response.followup(content, **kwargs)

class InteractionChannelProxy:
    """Channel facade that routes legacy send() calls through an interaction."""

    def __init__(self, interaction: Any, response: InteractionResponseAdapter) -> None:
        self._interaction = interaction
        self._response = response

    async def send(self, content: str | None = None, **kwargs: Any) -> Any:
        return await self._response.send(content, **kwargs)

    def __getattr__(self, name: str) -> Any:
        channel = self._interaction.channel
        return getattr(channel, name)


class LegacyInteractionMessage:
    """Expose the message attributes expected by existing command handlers.

    The interaction itself cannot be deleted or reacted to like a user message.
    Response sends are routed through the interaction response adapter.
    """

    def __init__(
        self,
        interaction: Any,
        content: str = "",
        response: InteractionResponseAdapter | None = None,
        attachments: tuple[Any, ...] | None = None,
        edit_deferred_response: bool = False,
    ) -> None:
        self._interaction = interaction
        self._response = response or InteractionResponseAdapter(
            interaction, edit_deferred_response=edit_deferred_response
        )
        self.suppress_music_announcement = self._response.ephemeral
        self.author = interaction.user
        self.guild = interaction.guild
        self.channel = InteractionChannelProxy(interaction, self._response)
        self.content = content
        self.attachments = (
            tuple(attachments)
            if attachments is not None
            else tuple(getattr(interaction, "attachments", ()))
        )
        self.created_at = interaction.created_at
        self.id = interaction.id
        self.is_interaction = True

    async def delete(self) -> None:
        # Slash invocations are not Discord messages and cannot be deleted.
        return None

    async def add_reaction(self, emoji: str) -> None:
        raise NotImplementedError(
            "Reactions on Slash invocations must be replaced with Discord Views."
        )

    def __getattr__(self, name: str) -> Any:
        return getattr(self._interaction, name)

