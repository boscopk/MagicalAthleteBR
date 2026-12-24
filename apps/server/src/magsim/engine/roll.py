from __future__ import annotations

from typing import TYPE_CHECKING, cast

from magsim.core.events import (
    AbilityTriggeredEvent,
    BaseValueModificationEvent,
    ExecuteMainMoveEvent,
    MoveDistanceQuery,
    PerformMainRollEvent,
    Phase,
    ResolveMainMoveEvent,
    RollData,
    RollModificationWindowEvent,
    RollResultEvent,
    TripRecoveryEvent,
)
from magsim.core.mixins import (
    DieRollHookMixin,
    FixedDieMixin,
    MainMoveInterceptorMixin,
    MainRollMixin,
    RollModificationMixin,
)
from magsim.core.state import is_active
from magsim.engine.movement import push_move

if TYPE_CHECKING:
    from magsim.core.interactive import CompletedRoll, RollKind
    from magsim.core.types import D6Values, Source
    from magsim.engine.game_engine import GameEngine


def log_roll_breakdown(
    engine: GameEngine,
    base_value: int,
    modifier_sources: list[tuple[str, int]],
    final_value: int,
    *,
    is_override: bool = False,
) -> None:
    """
    Logs the roll breakdown in a standardized format.
    Can be used by the main roll handler or abilities that override values (e.g. Alchemist).
    """
    roll_type = "Base Value Override" if is_override else "Dice Roll"

    if modifier_sources:
        parts = [f"{name}({delta:+d})" for name, delta in modifier_sources]
        mods_str = " + ".join(parts)
        total_delta = sum(delta for _, delta in modifier_sources)
        engine.log_info(
            f"{roll_type}: {base_value} | Mods: {mods_str} = {total_delta:+d} -> Result: {final_value}",
        )
    else:
        engine.log_info(f"{roll_type}: {base_value} | Mods: 0 -> Result: {final_value}")


def report_base_value_change(
    engine: GameEngine,
    racer_idx: int,
    old_value: float,
    new_value: int,
    source: Source,
) -> None:
    """Helper to emit telemetry event for base value manipulation."""
    engine.push_event(
        BaseValueModificationEvent(
            target_racer_idx=racer_idx,
            responsible_racer_idx=racer_idx,  # Usually self
            old_value=old_value,
            new_value=new_value,
            source=source,
            phase=Phase.ROLL_WINDOW,
        ),
    )


def roll_die(engine: GameEngine, roller_idx: int) -> D6Values:
    """The single place where a d6 is rolled; ability hooks may force or reject values."""
    value = _roll_die(engine, roller_idx)
    if engine.on_die_rolled is not None:
        engine.on_die_rolled(roller_idx, value)
    return value


def _die_hooks(engine: GameEngine, roller_idx: int) -> list:
    roller = engine.get_racer(roller_idx)
    # Auras need a position; finished or eliminated racers still roll, unaffected.
    return (
        [
            (other, ability)
            for other in engine.get_active_racers()
            for ability in other.active_abilities
            if isinstance(ability, DieRollHookMixin)
        ]
        if is_active(roller)
        else []
    )


def _forced_die_value(engine: GameEngine, roller_idx: int, hooks: list) -> D6Values | None:
    """A value some power dictates (Stunner, a fixed die), or None to throw normally."""
    roller = engine.get_racer(roller_idx)
    for other, ability in hooks:
        if (forced := ability.forced_die_value(engine, other, roller)) is not None:
            return cast("D6Values", forced)

    for mod in roller.modifiers:
        if (
            isinstance(mod, FixedDieMixin)
            and (fixed := mod.fixed_die_value(engine, roller_idx)) is not None
        ):
            return cast("D6Values", fixed)
    return None


def _die_rejected(engine: GameEngine, roller_idx: int, value: int, hooks: list) -> bool:
    """Powers such as Party Pooper may force a value to be thrown again."""
    roller = engine.get_racer(roller_idx)
    return any([a.rejects_die_value(engine, o, roller, value) for o, a in hooks])


def _roll_die(engine: GameEngine, roller_idx: int) -> D6Values:
    hooks = _die_hooks(engine, roller_idx)
    if (forced := _forced_die_value(engine, roller_idx, hooks)) is not None:
        return forced
    while True:
        value = engine.rng.randint(1, 6)
        if not _die_rejected(engine, roller_idx, value, hooks):
            return cast("D6Values", value)


def thrown_die(
    engine: GameEngine,
    roller_idx: int,
    *,
    key: tuple,
    kind: RollKind,
    ability_name: str | None = None,
) -> tuple[D6Values, CompletedRoll | None]:
    """A die thrown by a player at the table (main move, duel, ...).

    Same rules as roll_die: a forced value needs no throw, and a rejected value
    is thrown again (each throw is its own interactive roll).
    """
    hooks = _die_hooks(engine, roller_idx)
    forced = _forced_die_value(engine, roller_idx, hooks)
    if forced is not None:
        if engine.on_die_rolled is not None:
            engine.on_die_rolled(roller_idx, forced)
        return forced, None
    attempt = 0
    while True:
        completed_roll = engine.request_roll_sequence(
            key=(*key, attempt) if attempt else key,
            kind=kind,
            participants=(roller_idx,),
            ability_name=ability_name,
        )
        value = cast("D6Values", completed_roll.values[0])
        if engine.on_die_rolled is not None:
            engine.on_die_rolled(roller_idx, value)
        if not _die_rejected(engine, roller_idx, value, hooks):
            return value, completed_roll
        attempt += 1


def _thrown_main_die(
    engine: GameEngine, roller_idx: int, current_serial: int,
) -> tuple[D6Values, CompletedRoll | None, str | None]:
    scheduled_serial = (
        engine.current_processing_event.serial
        if engine.current_processing_event is not None
        else current_serial
    )
    value, completed_roll = thrown_die(
        engine,
        roller_idx,
        key=("main", scheduled_serial, roller_idx, current_serial),
        kind="MAIN_ROLL",
    )
    return value, completed_roll, completed_roll.result_id(0) if completed_roll else None


def handle_perform_main_roll(engine: GameEngine, event: PerformMainRollEvent) -> None:
    racer = engine.get_racer(event.target_racer_idx)
    if racer.tripped and not engine.rolls_while_tripped(racer.idx):
        engine.log_info(f"Skipping roll because {racer.repr} is tripped.")
        racer.main_move_consumed = True
        return

    if racer.main_move_consumed:
        engine.log_info(f"Skipping roll because {racer.repr} already used main move.")
        return

    engine.state.roll_state.serial_id += 1
    current_serial = engine.state.roll_state.serial_id

    roll_state = engine.state.roll_state
    producer = next(
        (a for a in racer.active_abilities if isinstance(a, MainRollMixin)),
        None,
    )
    if racer.roll_override is not None:
        source, base = racer.roll_override
        # An override stands in for the die, so no roll identity survives.
        roll_state.dice_value = None
        roll_state.dice_values = ()
        roll_state.dice_result_ids = ()
        roll_state.roll_session_id = None
        roll_state.roll_result_id = None
        roll_state.no_move_by = None
        racer.can_reroll = False

        report_base_value_change(
            engine,
            racer.idx,
            old_value=3.5,
            new_value=base,
            source=source,
        )

        racer.roll_override = None  # Consume it
    elif producer is not None and (active := engine.get_active_racer(racer.idx)):
        result = producer.roll_main(engine, active, engine.get_agent(racer.idx))
        base = result.base_value
        roll_state.dice_value = result.counting_die
        roll_state.dice_values = result.dice
        roll_state.no_move_by = producer.name if result.no_move else None
        racer.can_reroll = True
    else:
        base, completed_roll, result_id = _thrown_main_die(engine, racer.idx, current_serial)
        roll_state.dice_value = base
        roll_state.dice_values = (base,)
        roll_state.dice_result_ids = (result_id,) if result_id else ()
        roll_state.roll_session_id = completed_roll.id if completed_roll else None
        roll_state.roll_result_id = result_id
        roll_state.no_move_by = None
        racer.can_reroll = True

    engine.state.roll_state.base_value = base

    query = MoveDistanceQuery(event.target_racer_idx, base)

    # Apply ALL modifiers attached to this racer
    roll_event_triggered_events: list[AbilityTriggeredEvent] = []

    # Capture Breakdown
    modifier_breakdown: list[RollData] = []

    for mod in engine.get_racer(event.target_racer_idx).modifiers:
        if isinstance(mod, RollModificationMixin):
            val_before = query.final_value

            roll_event_triggered_events.extend(
                mod.modify_roll(
                    query,
                    mod.owner_idx,
                    engine,
                    rolling_racer_idx=event.target_racer_idx,
                ),
            )

            val_after = query.final_value
            delta = val_after - val_before

            if delta != 0 and mod.owner_idx is not None:
                modifier_breakdown.append(
                    RollData(rolling_racer_idx=mod.owner_idx, delta=delta),
                )

    final = query.final_value
    engine.state.roll_state.final_value = final

    log_roll_breakdown(
        engine,
        base_value=base,
        modifier_sources=query.modifier_sources,
        final_value=final,
        is_override=False,
    )

    # Fire Window
    engine.push_event(
        RollModificationWindowEvent(
            target_racer_idx=event.target_racer_idx,
            current_roll_val=final,
            roll_serial=current_serial,
            responsible_racer_idx=event.target_racer_idx,
            source=event.source,
            modifier_breakdown=query.modifier_sources,
        ),
    )

    # Fire Resolution with Breakdown
    engine.push_event(
        ResolveMainMoveEvent(
            target_racer_idx=event.target_racer_idx,
            roll_serial=current_serial,
            responsible_racer_idx=event.responsible_racer_idx,
            source=event.source,
            roll_event_triggered_events=roll_event_triggered_events,
            modifier_breakdown=modifier_breakdown,  # Pass it
        ),
    )


def resolve_main_move(engine: GameEngine, event: ResolveMainMoveEvent) -> None:
    """Resolves the roll window."""
    if event.roll_serial != engine.state.roll_state.serial_id:
        engine.log_debug("Ignoring stale roll resolution (Re-roll occurred).")
        return

    if (no_move_by := engine.state.roll_state.no_move_by) is not None:
        engine.skip_main_move(
            responsible_racer_idx=event.target_racer_idx,
            source=no_move_by,
            skipped_racer_idx=event.target_racer_idx,
        )

    # Notify listeners (RollResultEvent) - Phase 20 (MAIN_ACT)
    engine.push_event(
        RollResultEvent(
            target_racer_idx=event.target_racer_idx,
            responsible_racer_idx=event.responsible_racer_idx,
            source=event.source,
            dice_value=engine.state.roll_state.dice_value,
            dice_values=engine.state.roll_state.dice_values,
            base_value=engine.state.roll_state.base_value,
            final_value=engine.state.roll_state.final_value,
            roll_serial=event.roll_serial,
            roll_session_id=engine.state.roll_state.roll_session_id,
            roll_result_id=engine.state.roll_state.roll_result_id,
            phase=Phase.MAIN_ACT,
            modifier_breakdown=event.modifier_breakdown,  # Pass it
        ),
    )

    # 1. Fire triggered events
    for ability_triggered_event in event.roll_event_triggered_events:
        engine.push_event(ability_triggered_event)

    # 2. Schedule Execution
    engine.push_event(
        ExecuteMainMoveEvent(
            target_racer_idx=event.target_racer_idx,
            responsible_racer_idx=event.responsible_racer_idx,
            source=event.source,
            roll_serial=event.roll_serial,
        ),
    )


def handle_execute_main_move(engine: GameEngine, event: ExecuteMainMoveEvent) -> None:
    """Actually performs the move if it hasn't been cancelled."""
    racer = engine.get_racer(event.target_racer_idx)

    if racer.tripped and engine.rolls_while_tripped(racer.idx):
        engine.log_info(f"{racer.repr} recovers from Trip after the main move.")
        racer.tripped = False
        tripping_racers = racer.tripping_racers
        racer.tripping_racers = []
        engine.push_event(
            TripRecoveryEvent(
                target_racer_idx=racer.idx,
                tripping_racers=tripping_racers,
                lost_main_move=False,
                responsible_racer_idx=None,
                source="System",
            ),
        )

    if racer.main_move_consumed:
        engine.log_debug(
            f"Skipping execution: {racer.repr} main move was consumed/cancelled.",
        )
        return

    dist = engine.state.roll_state.final_value
    if (active := engine.get_active_racer(racer.idx)) and any(
        isinstance(mod, MainMoveInterceptorMixin)
        and mod.intercept_main_move(engine, active, dist)
        for mod in racer.modifiers
    ):
        return
    if dist != 0:
        push_move(
            engine=engine,
            moved_racer_idx=event.target_racer_idx,
            distance=dist,
            phase=Phase.MOVE_EXEC,
            source="System",
            responsible_racer_idx=None,
            emit_ability_triggered="never",
            is_main_move=True,
        )


def trigger_reroll(engine: GameEngine, source_idx: int, source: Source) -> None:
    """
    Cancels the current roll resolution and schedules a new roll immediately.
    """
    engine.log_info(
        f"RE-ROLL TRIGGERED by {engine.get_racer(source_idx).repr} ({source})",
    )
    engine.state.roll_state.serial_id += 1
    engine.push_event(
        PerformMainRollEvent(
            target_racer_idx=engine.state.current_racer_idx,
            phase=Phase.ROLL_DICE,
            source=source,
            responsible_racer_idx=engine.state.current_racer_idx,
        ),
    )
