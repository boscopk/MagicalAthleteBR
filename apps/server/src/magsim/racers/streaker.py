from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, override

from magsim.core.abilities import Ability
from magsim.core.events import (
    AbilityTriggeredEvent,
    AbilityTriggeredEventOrSkipped,
    GameEvent,
    PassingEvent,
    TurnStartEvent,
)

if TYPE_CHECKING:
    from magsim.core.agent import Agent
    from magsim.core.state import ActiveRacerState
    from magsim.core.types import AbilityName
    from magsim.engine.game_engine import GameEngine


@dataclass
class StreakerPass(Ability):
    name: AbilityName = "StreakerPass"
    triggers: tuple[type[GameEvent], ...] = (PassingEvent, TurnStartEvent)
    # Card: "When I pass any racers, I get 1 point." Any move counts, once per move.
    scored_moves: set[int] = field(default_factory=set)

    @override
    def execute(
        self,
        event: GameEvent,
        owner: ActiveRacerState,
        engine: GameEngine,
        agent: Agent,
    ) -> AbilityTriggeredEventOrSkipped:
        if isinstance(event, TurnStartEvent):
            self.scored_moves.clear()
            return "skip_trigger"

        if (
            not isinstance(event, PassingEvent)
            or event.passing_racer_idx != owner.idx
            or (event.move_id is not None and event.move_id in self.scored_moves)
        ):
            return "skip_trigger"
        if event.move_id is not None:
            self.scored_moves.add(event.move_id)

        owner.victory_points += 1
        engine.log_info(
            f"{owner.repr} streaks past a racer and gains 1 VP "
            f"(Total: {owner.victory_points}).",
        )
        return AbilityTriggeredEvent(
            responsible_racer_idx=owner.idx,
            source=self.name,
            phase=event.phase,
            target_racer_idx=owner.idx,
        )
