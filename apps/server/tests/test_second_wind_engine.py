"""Second Wind rules wired into the online (interactive) engine."""

from magsim.core.interactive import RollBroker, RollRequired
from magsim.engine.board import BOARD_DEFINITIONS
from magsim.engine.game_engine import TurnProgress
from magsim.engine.scenario import GameScenario, RacerConfig


def throw_until_turn_ends(engine, values):
    """Drive one turn the way the table does: each die is thrown on request."""
    values = list(values)
    engine.start_turn()
    while True:
        progress = engine.continue_turn()
        if progress is TurnProgress.TURN_COMPLETE:
            return values
        assert progress is TurnProgress.WAITING_FOR_ROLL
        if engine.roll_broker.pending is None:
            engine.request_main_roll()
        else:
            engine.roll_broker.submit(values.pop(0))


def test_party_pooper_sends_a_thrown_six_back_to_the_table():
    scenario = GameScenario(
        [RacerConfig(0, "Centaur", abilities=set()), RacerConfig(1, "PartyPooper", start_pos=5)],
        seed=1,
    )
    engine = scenario.engine

    leftover = throw_until_turn_ends(engine, [6, 6, 3, 1])

    assert leftover == [1]  # two sixes rejected, the 3 counts
    assert engine.get_racer(0).position == 3
    assert engine.get_racer(1).position == 7  # +1 for each rejected six
    assert engine.bug_reason is None


def test_roll_broker_allows_a_second_throw_in_the_same_event():
    broker = RollBroker()
    kwargs = {"kind": "MAIN_ROLL", "participants": (0,)}
    for attempt in range(2):
        try:
            broker.request(key=("a",), **kwargs)
        except RollRequired:
            broker.submit(6)
    first = broker.request(key=("a",), **kwargs)
    try:
        broker.request(key=("a", 1), **kwargs)
    except RollRequired:
        broker.submit(2)
    # Replaying the event after a rewind sees both throws again.
    assert broker.request(key=("a",), **kwargs).values == first.values == (6,)
    assert broker.request(key=("a", 1), **kwargs).values == (2,)
    broker.commit()
    assert broker.pending is None and not broker.completed


def test_racer_pool_limits_what_copy_draws_can_pick():
    scenario = GameScenario([RacerConfig(0, "Centaur"), RacerConfig(1, "Banana")], seed=4)
    scenario.state.racer_pool = frozenset({"Centaur", "Banana", "Blimp", "Coach"})
    assert scenario.state.available_racers == {"Blimp", "Coach"}


def test_new_boards_are_available_to_the_engine():
    assert {"TwistyTwirl", "WhirlyWorld"} <= set(BOARD_DEFINITIONS)
