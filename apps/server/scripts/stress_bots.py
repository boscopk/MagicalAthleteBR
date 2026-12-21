"""Stress-test bots: play many complete matches with only bots/auto-play seats.

Usage (from apps/server):
    uv run python scripts/stress_bots.py --games 50 --players 5

Reports every match that stalls (no bot obligation while the game is not
finished) or raises, together with the phase and the last events.
"""
from __future__ import annotations

import argparse
import asyncio
import random
import sys
import traceback
from collections import Counter
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from magical_athlete import rooms as room_module  # noqa: E402
from magical_athlete.game import GamePhase, MagsimGameEngine, Player  # noqa: E402
from magical_athlete.protocol import AddBotIntent, SetAutoDealIntent, SetVariantIntent, StartGameIntent  # noqa: E402
from magical_athlete.rooms import InMemoryRoomRepository, RoomManager, RoomPlayer  # noqa: E402


class NullSocket:
    def __init__(self) -> None:
        self.last: list[dict] = []

    async def send_json(self, message: dict) -> None:
        self.last.append(message)
        del self.last[:-30]

    async def close(self, code: int = 1000, reason: str = "") -> None:
        return None


async def play(seed: int, players: int, auto_deal: bool, double: bool) -> tuple[bool, str]:
    room_module.ROLL_ANIMATION_LEAD_SECONDS = 0
    repository = InMemoryRoomRepository()
    room = await repository.create(4, MagsimGameEngine(random.Random(seed)))
    host = Player("host", "Host")
    socket = NullSocket()
    room.players = {"host": RoomPlayer(host, "t", socket=socket, auto_play=True)}
    room.game_state = room.engine.create_game((host,))
    manager = RoomManager(repository, local_timers=False, rng=random.Random(seed))
    for i in range(players - 1):
        await manager.handle_intent(room, "host", AddBotIntent(type="ADD_BOT", actionId=f"b{i}"))
    if auto_deal:
        await manager.handle_intent(room, "host", SetAutoDealIntent(type="SET_AUTO_DEAL", actionId="ad", autoDeal=True))
    if double and players == 3:
        await manager.handle_intent(room, "host", SetVariantIntent(type="SET_VARIANT", actionId="v", doubleRacer=True))
    await manager.handle_intent(room, "host", StartGameIntent(type="START_GAME", actionId="start"))
    steps = 0
    while room.game_state.phase != GamePhase.FINISHED:
        steps += 1
        if steps > 20000:
            return False, f"too many steps in {room.game_state.phase}"
        if room.bot_deadline is None:
            state = room.game_state
            errors = [m for m in socket.last if m.get("type") == "ERROR"]
            return False, (
                f"STALL phase={state.phase} status={state.resolution_status} "
                f"pendingRoll={bool(state.pending_roll)} pendingDecision={state.pending_decision and state.pending_decision.get('abilityName')} "
                f"errors={errors[-2:]}"
            )
        ok = await manager.resolve_bot_action(room, room.bot_deadline + timedelta(seconds=1))
        if not ok and room.bot_deadline is None and room.game_state.phase != GamePhase.FINISHED:
            continue
    return True, f"steps={steps}"


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=30)
    parser.add_argument("--players", type=int, nargs="*", default=[2, 3, 4, 5, 6])
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    failures: Counter[str] = Counter()
    total = 0
    step_counts: list[tuple[int, int, int]] = []
    for players in args.players:
        for game in range(args.games):
            seed = args.seed * 100000 + players * 1000 + game
            auto_deal = game % 2 == 0
            double = game % 3 == 0
            total += 1
            try:
                ok, info = await play(seed, players, auto_deal, double)
            except Exception as error:  # noqa: BLE001
                ok, info = False, f"EXCEPTION {error!r}\n{traceback.format_exc(limit=6)}"
            if ok:
                step_counts.append((int(info.split('=')[1]), players, seed))
            if not ok:
                failures[info.splitlines()[0][:160]] += 1
                print(f"[FAIL] players={players} seed={seed} autoDeal={auto_deal}: {info}")
    if step_counts:
        step_counts.sort()
        print("steps median", step_counts[len(step_counts) // 2][0], "longest", step_counts[-5:])
    print(f"\n{total - sum(failures.values())}/{total} matches finished")
    for reason, count in failures.most_common():
        print(f"  {count}x {reason}")


if __name__ == "__main__":
    asyncio.run(main())
