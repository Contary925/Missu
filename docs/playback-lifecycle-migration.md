# Playback lifecycle migration

Branch: `feature/playback-lifecycle`

## Goal

Consolidate the music playback runtime around one explicit per-guild lifecycle.
The migration must preserve existing text/slash command contracts and the
current queue semantics while removing competing ownership of playback state.

## Current runtime map (baseline)

### Entry points that can start or replace audio

- `play()` routes search, favlist, recommendations, random and everything.
- `play_favlist()` and the playlist/favlist flows reach `add_and_play()`.
- `push()` can delegate to `play()`; `playnum()` pushes a queue item and skips.
- `restart()` and `repeat()` mutate the queue and stop the voice client.
- Player seek controls stop the current source and call `play_song()` directly.
- Voice recovery in `watchdog.recover_voice_connection()` reconnects and calls
  `play_song()` directly.
- The normal completion callback calls `handle_song_finished()`, which advances
  the queue and starts the next track.

### Entry points that stop or alter active playback

- `skip()` marks a manual skip and calls `voice_client.stop()`.
- Player Skip does the same from a Discord interaction.
- `stop()` invalidates pending work, disconnects and clears guild state.
- `pause()` / `resume()` and the player toggle alter voice state and timing.
- Player seek/restart replace the FFmpeg source without changing the queue item.
- Watchdog recovery replaces the voice connection and resumes at a computed offset.

### Runtime observers and state consumers

- FFmpeg's `after` callback schedules `handle_song_finished()` onto the event loop.
- `voice_watchdog()` observes connection health and starts recovery.
- `player._player_update_loop()` polls queue/voice state and edits the player message.
- `player.playback_position()` derives position from timing dictionaries.
- `now_playing()` registers/replaces the player message and view.

## Existing state split

`music.py` owns queue and manual-skip state plus four timing dictionaries:
`playback_started_at`, `playback_start_offsets`, `playback_paused_at`,
`playback_paused_total`.

`watchdog.py` owns generation counters, recovery locks, recovery channel,
recovery flags and reconnect retry state. It also exposes generation helpers
that playback code imports.

`player.py` owns player messages, views and update tasks, but reads queue,
voice and timing state from the other modules.

This split creates lifecycle races: stop/skip/seek/recovery all stop or replace
audio through different paths; completion callbacks can arrive later; the player
poller can observe a temporary mismatch between queue and voice state.

## Migration invariant

Every source start/replacement receives a monotonically increasing generation.
Any delayed completion, refresh, or recovery continuation must verify that its
generation is still current before mutating queue/session state. Stop invalidates
all outstanding work. A user skip must be distinguishable from natural
completion; a seek/recovery replacement must not advance the queue or trigger
track-start side effects.

## Intended lifecycle (target)

```text
IDLE
  -> CONNECTING
  -> READY
  -> STARTING -> PLAYING <-> PAUSED
                   |  ^
                   v  |
             REPLACING (seek / refresh / recovery)
                   |
                   v
             ADVANCING -> STARTING
                   |
                   v
             DRAINING -> IDLE

Any active state -> STOPPING -> IDLE
Connection loss -> RECOVERING -> REPLACING/PLAYING
```

The state machine is per guild. The queue remains the ordered source of tracks;
the lifecycle owns the active session, generation, current source identity,
timing and cancellation/cleanup coordination.

## Work completed in this branch

- Added `functions/music/playback_lifecycle.py` as the owner of per-guild
  generations, timing, pause accounting, manual-skip markers, playback text
  channels and lifecycle states.
- Added explicit states: `IDLE`, `CONNECTING`, `READY`, `STARTING`,
  `PLAYING`, `PAUSED`, `REPLACING`, `RECOVERING`, `ADVANCING`,
  `DRAINING` and `STOPPING`.
- Routed all FFmpeg source starts through `PlaybackLifecycle.start_source()` and
  all explicit source stops through `PlaybackLifecycle.stop_source()`.
- Moved timing calculations out of `music.py` and `player.py`.
- Invalidated the old generation before player seek and restart stop the source,
  preventing its delayed callback from advancing the queue.
- Reworked restart to replace the current source at offset zero rather than
  relying on a stop callback to requeue and restart it.
- Treat paused voice playback as active while adding tracks, preventing queue
  insertion from attempting to start a second source over a paused one.
- Preserve paused state and freeze the playback offset at the first detected
  voice outage, across all reconnect retries.
- Retain the last voice channel when Discord removes the disconnected
  VoiceClient, so watchdog recovery can reconnect even when
  `guild.voice_client` is already None.
- Guard asynchronous voice connection setup with a generation token so a
  concurrent stop cannot leave a newly connected voice client behind.
- Make player-message retirement wait for the lifecycle to reach `IDLE`.
- Added an idempotent completion claim so duplicate callbacks for one
  generation cannot advance the queue twice.
- Routed stop, natural drain, reconnect and URL refresh through lifecycle state
  transitions. Existing watchdog helpers and legacy timing dictionaries remain
  compatibility aliases while downstream imports are audited.


## SQLCipher session integration

- `main.py` initializes the existing SQLCipher database through
  `functions/database/runtime.py` after `.env` has been loaded.
- Schema migration 4 adds a partial index over open playback sessions to make
  orphan recovery efficient; existing schema-v3 data is retained.
- Session timestamps are UTC-aware and are persisted by the existing repository
  as Unix milliseconds.
- `session_tracker.py` creates one `PlaybackSession` per track playback and
  stores its database ID in `PlaybackLifecycle`.
- Seek, restart, stream URL refresh and watchdog recovery preserve the same
  playback session. Advancing to another track creates a new session.
- Completion reasons are `finished`, `skipped`, `stopped` and `error`.
  Stopping the queue and graceful process shutdown close the active session as
  `stopped`.
- `finish_playback_session()` also closes all remaining listening intervals
  transactionally through the existing repository.
- `on_voice_state_update` reconciles listeners against Missu's current voice
  channel. Joining creates an interval; leaving or moving away closes it.
  Muted, deafened and AFK users are not filtered out.
- Pause and skip close active listening intervals without prematurely ending
  the database playback row; resume creates new intervals. The watchdog closes
  intervals as soon as it detects voice loss and reopens them after audio
  resumes, while preserving the same playback session.
- Graceful shutdown closes all playback sessions still owned by the process.

- On database initialization, orphaned playback sessions left open by a crash
  are closed with `end_reason="error"`; their still-open listening intervals
  are closed in the same transaction and their listened duration is calculated.
- Recovery only scans sessions whose `ended_at` is NULL and whose
  `started_at` is not in the future. A partial index on open playback rows
  keeps the recurring startup lookup independent of completed history size.
  The index is created once by schema migration 4. A second recovery run is
  idempotent and normal startup does not rewrite completed history.

## Tests added

- Added `tests/test_playback_lifecycle.py` covering generation invalidation,
  duplicate completion claims, pause-aware timing, source-start validation and
  session cleanup.
- Added `tests/test_session_tracker.py` covering playback-session preservation,
  listener reconciliation, pause/resume, disconnects and inclusion of muted,
  deafened and AFK members.
- Added `tests/test_database_recovery.py` covering orphan recovery, listener
  duration calculation, idempotency and future-dated row protection.
- Added `tests/test_watchdog_recovery.py` covering channel retention and the
  frozen playback offset/pause state across reconnect retries.
- Run them with `python3 -m unittest discover -s tests`. They have been
  added but have not yet been executed in this remote editing session.

## Remaining migration work

1. Run the lifecycle tests and the repository's existing test suite locally.
2. Audit all repository call sites and verify no code bypasses the lifecycle
   source-start boundary.
3. Execute the new database-recovery tests and verify startup behavior locally.
4. Add integration tests with mocked voice clients for normal completion,
   manual skip, stop, seek, expired URL refresh and reconnect.
5. Verify startup and shutdown with the branch's Git synchronization disabled:
   the existing sync implementation intentionally targets `main`, so a
   feature-branch test run must set `DISABLE_GIT_SYNC=1` in `.env`.

## Safety constraints

- Do not modify `main` or merge this branch during the migration.
- Preserve public command and slash-command behavior.
- Preserve queue ordering, push/pin/repeat semantics, ratings and silent mode.
- Preserve reconnect resume offsets and prevent stale FFmpeg callbacks from
  advancing a newer track.
- Keep changes incremental; do not rename/rewrite unrelated command variables.
