"""Per-guild owner of the music playback lifecycle."""

from __future__ import annotations

import time


class PlaybackLifecycle:
    """Own session generations, timing and the active audio source boundary."""

    def __init__(self) -> None:
        self._generations: dict[int, int] = {}
        self.started_at: dict[int, float] = {}
        self.start_offsets: dict[int, float] = {}
        self.paused_at: dict[int, float] = {}
        self.paused_total: dict[int, float] = {}
        self.manual_skips: set[int] = set()
        self.text_channels: dict[int, object] = {}
        self.states: dict[int, str] = {}
        self._completed_generations: dict[int, int] = {}
        self.playback_session_ids: dict[int, int] = {}
        self.active_sources: dict[int, object] = {}

    @property
    def generations(self) -> dict[int, int]:
        return self._generations

    def generation(self, guild_id: int) -> int:
        return self._generations.get(guild_id, 0)

    def next_generation(self, guild_id: int) -> int:
        generation = self.generation(guild_id) + 1
        self._generations[guild_id] = generation
        return generation

    def is_current(self, guild_id: int, generation: int) -> bool:
        return self.generation(guild_id) == generation

    def invalidate(self, guild_id: int) -> int:
        generation = self.next_generation(guild_id)
        self.active_sources.pop(guild_id, None)
        return generation

    def claim_completion(self, guild_id: int, generation: int) -> bool:
        """Allow exactly one completion handler for the current generation."""
        if not self.is_current(guild_id, generation):
            return False
        if self._completed_generations.get(guild_id) == generation:
            return False
        self._completed_generations[guild_id] = generation
        self.active_sources.pop(guild_id, None)
        return True

    def begin_track(self, guild_id: int, start_offset: float = 0.0) -> int:
        generation = self.next_generation(guild_id)
        self.states[guild_id] = "STARTING"
        self.started_at[guild_id] = time.monotonic()
        self.start_offsets[guild_id] = max(0.0, float(start_offset))
        self.paused_at.pop(guild_id, None)
        self.paused_total[guild_id] = 0.0
        return generation

    def position(self, guild_id: int) -> float:
        started_at = self.started_at.get(guild_id)
        if started_at is None:
            return self.start_offsets.get(guild_id, 0.0)
        paused_at = self.paused_at.get(guild_id)
        endpoint = paused_at if paused_at is not None else time.monotonic()
        elapsed = endpoint - started_at - self.paused_total.get(guild_id, 0.0)
        return max(0.0, self.start_offsets.get(guild_id, 0.0) + elapsed)

    def pause(self, guild_id: int) -> None:
        self.paused_at[guild_id] = time.monotonic()
        self.states[guild_id] = "PAUSED"

    def resume(self, guild_id: int) -> None:
        self.states[guild_id] = "PLAYING"
        paused_at = self.paused_at.pop(guild_id, None)
        if paused_at is not None:
            self.paused_total[guild_id] = (
                self.paused_total.get(guild_id, 0.0)
                + time.monotonic() - paused_at
            )

    def set_playback_session_id(self, guild_id: int, session_id: int) -> None:
        self.playback_session_ids[guild_id] = session_id

    def playback_session_id(self, guild_id: int) -> int | None:
        return self.playback_session_ids.get(guild_id)

    def clear_playback_session_id(self, guild_id: int) -> None:
        self.playback_session_ids.pop(guild_id, None)

    def set_text_channel(self, guild_id: int, channel) -> None:
        self.text_channels[guild_id] = channel

    def text_channel(self, guild_id: int):
        return self.text_channels.get(guild_id)

    def set_state(self, guild_id: int, state: str) -> None:
        self.states[guild_id] = state

    def state(self, guild_id: int) -> str:
        return self.states.get(guild_id, "IDLE")

    def clear_session_metadata(self, guild_id: int) -> None:
        self.clear_timing(guild_id)
        self.states[guild_id] = "IDLE"
        self.text_channels.pop(guild_id, None)
        self.playback_session_ids.pop(guild_id, None)
        self.active_sources.pop(guild_id, None)
        self.manual_skips.discard(guild_id)

    def clear_timing(self, guild_id: int) -> None:
        self.started_at.pop(guild_id, None)
        self.start_offsets.pop(guild_id, None)
        self.paused_at.pop(guild_id, None)
        self.paused_total.pop(guild_id, None)

    def stop_source(
        self,
        voice_client,
        state: str,
        invalidate: bool = False,
    ) -> int:
        """Stop the active source through the lifecycle boundary."""
        guild_id = voice_client.guild.id
        generation = self.invalidate(guild_id) if invalidate else self.generation(guild_id)
        self.states[guild_id] = state
        voice_client.stop()
        self.active_sources.pop(guild_id, None)
        return generation

    def start_source(self, voice_client, source, after, generation: int) -> bool:
        """Start audio only while its owning playback generation is current."""
        guild_id = voice_client.guild.id
        if not self.is_current(guild_id, generation):
            cleanup = getattr(source, "cleanup", None)
            if cleanup is not None:
                cleanup()
            return False
        try:
            voice_client.play(source, after=after)
        except Exception:
            cleanup = getattr(source, "cleanup", None)
            if cleanup is not None:
                cleanup()
            self.clear_timing(guild_id)
            self.states[guild_id] = "READY"
            raise
        self.active_sources[guild_id] = source
        self.states[guild_id] = "PLAYING"
        return True


playback_lifecycle = PlaybackLifecycle()
