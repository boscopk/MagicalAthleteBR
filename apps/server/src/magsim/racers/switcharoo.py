from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Self, override

from magsim.core.abilities import Ability
from magsim.core.agent import (
    SelectionDecisionContext,
    SelectionDecisionMixin,
    SelectionInteractive,
)
from magsim.core.events import (
    AbilityTriggeredEvent,
    AbilityTriggeredEventOrSkipped,
    GameEvent,
    TurnEndEvent,
)
from magsim.core.state import ActiveRacerState
from magsim.racers import get_all_racer_stats

if TYPE_CHECKING:
    from magsim.core.agent import Agent
    from magsim.core.types import AbilityName
    from magsim.engine.game_engine import GameEngine


def trade_control(engine: GameEngine, a: int, b: int) -> None:
    """The players controlling racers a and b trade them.

    Tokens stay where they are. Points already earned this race belong to the
    players, so they go along with them.
    """
    state = engine.state
    ctrl_a, ctrl_b = state.controller_of(a), state.controller_of(b)
    state.controllers[a], state.controllers[b] = ctrl_b, ctrl_a
    racer_a, racer_b = engine.get_racer(a), engine.get_racer(b)
    racer_a.victory_points, racer_b.victory_points = (
        racer_b.victory_points,
        racer_a.victory_points,
    )


def _value(racer: ActiveRacerState) -> float:
    stats = get_all_racer_stats().get(racer.name)
    return racer.position + (stats.winrate if stats else 0.0) * 6.0


@dataclass
class SwitcharooTrade(Ability, SelectionDecisionMixin[ActiveRacerState]):
    name: AbilityName = "SwitcharooTrade"
    triggers: tuple[type[GameEvent], ...] = (TurnEndEvent,)

    @override
    def execute(
        self,
        event: GameEvent,
        owner: ActiveRacerState,
        engine: GameEngine,
        agent: Agent,
    ) -> AbilityTriggeredEventOrSkipped:
        if (
            not isinstance(event, TurnEndEvent)
            or engine.state.current_racer_idx != owner.idx
        ):
            return "skip_trigger"
        if (me := engine.get_active_racer(owner.idx)) is None:
            return "skip_trigger"

        my_player = engine.state.controller_of(me.idx)
        options = [
            r
            for r in engine.get_active_racers(except_racer_idx=me.idx)
            if abs(r.position - me.position) <= 1
            and engine.state.controller_of(r.idx) != my_player
        ]
        if not options:
            return "skip_trigger"

        target = agent.make_selection_decision(
            engine,
            ctx=SelectionDecisionContext[
                SelectionInteractive[ActiveRacerState],
                ActiveRacerState,
            ](
                source=self,
                event=event,
                game_state=engine.state,
                source_racer_idx=me.idx,
                options=options,
            ),
        )
        if target is None:
            return "skip_trigger"

        trade_control(engine, me.idx, target.idx)
        engine.log_info(f"{me.repr} trades players with {target.repr} using {self.name}!")
        return AbilityTriggeredEvent(
            responsible_racer_idx=me.idx,
            source=self.name,
            phase=event.phase,
            target_racer_idx=target.idx,
        )

    @override
    def get_baseline_selection_decision(
        self,
        engine: GameEngine,
        ctx: SelectionDecisionContext[Self, ActiveRacerState],
    ) -> ActiveRacerState | None:
        if (me := engine.get_active_racer(ctx.source_racer_idx)) is None:
            return None
        ahead = [r for r in ctx.options if r.position > me.position]
        return max(ahead, key=lambda r: r.position) if ahead else None

    @override
    def get_auto_selection_decision(
        self,
        engine: GameEngine,
        ctx: SelectionDecisionContext[Self, ActiveRacerState],
    ) -> ActiveRacerState | None:
        if (me := engine.get_active_racer(ctx.source_racer_idx)) is None:
            return None
        best = max(ctx.options, key=_value)
        return best if _value(best) > _value(me) + 0.5 else None
