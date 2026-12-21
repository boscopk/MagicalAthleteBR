"""Bots wait for client playback, never stall silently, and finish big tables."""
import random
from datetime import UTC, datetime, timedelta

import pytest

from magical_athlete import rooms as room_module
from magical_athlete.game import GamePhase, GameTransition, MagsimGameEngine, Player
from magical_athlete.protocol import AddBotIntent, StartGameIntent
from magical_athlete.rooms import (
    InMemoryRoomRepository,
    RoomManager,
    RoomPlayer,
    estimate_playback_seconds,
)
from test_rooms import RecordingSocket


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def bot_table(bots: int, *, seed: int = 5, auto_play: bool = True):
    repository = InMemoryRoomRepository()
    room = await repository.create(4, MagsimGameEngine(random.Random(seed)))
    host = Player("host", "Host")
    room.players = {"host": RoomPlayer(host, "token", socket=RecordingSocket(), auto_play=auto_play)}
    room.game_state = room.engine.create_game((host,))
    manager = RoomManager(repository, local_timers=False, rng=random.Random(seed))
    for index in range(bots):
        await manager.handle_intent(room, "host", AddBotIntent(type="ADD_BOT", actionId=f"bot-{index}"))
    return room, manager


def test_playback_estimate_counts_dice_moves_and_abilities():
    events = [
        {"type": "DICE_ROLLED", "value": 4, "rollResultId": "r1"},
        {"type": "DIE_ROLLED", "value": 4, "rollResultId": "r1"},  # same throw
        {"type": "RACER_MOVED", "from": 0, "to": 4, "source": "System"},
        {"type": "ABILITY_TRIGGERED", "abilityName": "LackeyLoyalty"},
    ]
    seconds = estimate_playback_seconds(events)
    # dice + move callout with 4 tiles + ability callout + closing camera hold
    assert seconds == pytest.approx(4.0 + 2.35 + 4 * 0.34 + 4.45 + 0.65)
    # A move caused by a power holds longer than a plain dice move.
    power_move = {"type": "RACER_MOVED", "from": 0, "to": 1, "source": "CoachBoost"}
    assert estimate_playback_seconds([power_move]) == pytest.approx(3.25 + 0.34 + 0.65)
    # An ability notice already shown as its own move is not replayed twice.
    move = {"type": "RACER_MOVED", "from": 2, "to": 3, "source": "ScoochStep",
            "sourcePlayerId": "p", "sourceAthleteId": "scoocher", "playerId": "p", "athleteId": "scoocher"}
    notice = {"type": "ABILITY_TRIGGERED", "abilityName": "ScoochStep",
              "sourcePlayerId": "p", "sourceAthleteId": "scoocher", "playerId": "p", "athleteId": "scoocher"}
    assert estimate_playback_seconds([notice, move]) == pytest.approx(estimate_playback_seconds([move]))
    assert estimate_playback_seconds([{"type": "TURN_CHANGED"}]) == 0
    assert estimate_playback_seconds([{"type": "RACER_MOVED", "from": 0, "to": 30}] * 20) == room_module.PLAYBACK_PACING_MAX_SECONDS


@pytest.mark.anyio
async def test_bot_waits_for_race_playback_and_human_timer_starts_after_it():
    from dataclasses import replace

    room, manager = await bot_table(1, auto_play=False)
    state = room.game_state
    # Simulate a race transition whose replay takes a while.
    racing = replace(state, phase=GamePhase.RACING)
    manager._note_playback_locked(room, GameTransition(racing, (
        {"type": "DICE_ROLLED", "value": 5, "rollResultId": "x"},
        {"type": "RACER_MOVED", "from": 0, "to": 5},
    )))
    remaining = manager._playback_remaining(room)
    assert remaining > 4
    # Playback windows queue up instead of overlapping.
    manager._note_playback_locked(room, GameTransition(racing, ({"type": "ABILITY_TRIGGERED"},)))
    assert manager._playback_remaining(room) > remaining + 3
    # Leaving the race clears the window.
    manager._note_playback_locked(room, GameTransition(replace(state, phase=GamePhase.CHARACTER_SELECTION), ()))
    assert room.playback_until is None


@pytest.mark.anyio
async def test_human_roll_deadline_includes_pending_playback(monkeypatch):
    monkeypatch.setattr(room_module, "ROLL_ANIMATION_LEAD_SECONDS", 0)
    room, manager = await bot_table(1, auto_play=True)
    await manager.handle_intent(room, "host", StartGameIntent(type="START_GAME", actionId="start"))
    # Drive the match until the human (auto-play off) must roll in a race.
    for _ in range(3000):
        state = room.game_state
        if (state.phase == GamePhase.RACING and state.resolution_status == "WAITING_FOR_ROLL"
                and state.active_player_id == "host" and state.pending_decision is None):
            break
        assert room.bot_deadline is not None, f"stalled in {state.phase}"
        await manager.resolve_bot_action(room, room.bot_deadline + timedelta(seconds=1))
    room.players["host"].auto_play = False
    room.playback_until = datetime.now(UTC) + timedelta(seconds=10)
    from dataclasses import replace

    room.game_state = replace(
        room.game_state, pending_roll={"id": "p", "throwIndex": 0, "nextPlayerId": "host"}
    )
    manager._sync_roll_timer_locked(room)
    assert room.roll_deadline is not None
    remaining = (room.roll_deadline - datetime.now(UTC)).total_seconds()
    assert remaining > room_module.ACTION_TIME_LIMIT_SECONDS + 9


@pytest.mark.anyio
async def test_rejected_bot_action_is_retried_then_left_to_timeouts(monkeypatch):
    room, manager = await bot_table(1, auto_play=False)
    await manager.handle_intent(room, "host", StartGameIntent(type="START_GAME", actionId="start"))
    assert room.bot_deadline is not None
    monkeypatch.setattr(manager, "_build_bot_intent", lambda *args: None)
    for attempt in range(room_module.BOT_RETRY_LIMIT):
        assert await manager.resolve_bot_action(room, room.bot_deadline + timedelta(seconds=1))
        assert room.bot_deadline is not None, f"bot gave up after {attempt + 1} failures"
    assert await manager.resolve_bot_action(room, room.bot_deadline + timedelta(seconds=1))
    assert room.bot_deadline is None


@pytest.mark.anyio
@pytest.mark.parametrize("bots,seed", [(4, 1), (4, 2), (5, 3)])
async def test_one_human_on_auto_play_against_bots_finishes_the_match(monkeypatch, bots, seed):
    monkeypatch.setattr(room_module, "ROLL_ANIMATION_LEAD_SECONDS", 0)
    room, manager = await bot_table(bots, seed=seed)
    await manager.handle_intent(room, "host", StartGameIntent(type="START_GAME", actionId="start"))
    for _ in range(6000):
        if room.game_state.phase == GamePhase.FINISHED:
            break
        assert room.bot_deadline is not None, f"stalled in {room.game_state.phase}"
        await manager.resolve_bot_action(room, room.bot_deadline + timedelta(seconds=1))
    assert room.game_state.phase == GamePhase.FINISHED
    assert len(room.game_state.players) == bots + 1


def test_weighted_pick_prefers_strong_racers():
    from magical_athlete.athletes import ATHLETE_BY_ID

    manager = RoomManager(InMemoryRoomRepository(), local_timers=False, rng=random.Random(0))
    weak, strong = ATHLETE_BY_ID["blimp"], ATHLETE_BY_ID["scoocher"]
    picks = [manager._weighted_pick([weak, strong], 1)[0].id for _ in range(400)]
    assert picks.count("scoocher") > picks.count("blimp") * 3
    pair = manager._weighted_pick([weak, strong], 2)
    assert {card.id for card in pair} == {"blimp", "scoocher"}
