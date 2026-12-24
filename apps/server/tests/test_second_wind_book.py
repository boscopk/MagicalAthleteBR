"""Clarifications from the Second Wind rulebook (racer info pages) not covered upstream."""

from magsim.ai.baseline_agent import BaselineAgent
from magsim.core.events import MoveCmdEvent, Phase, PostMoveEvent
from magsim.engine.scenario import GameScenario, RacerConfig


def plain(idx: int, start_pos: int = 0) -> RacerConfig:
    return RacerConfig(idx, "Centaur", abilities=set(), start_pos=start_pos)


def test_nemesis_moves_after_the_racer_who_rolled():
    game = GameScenario([plain(0), RacerConfig(1, "Nemesis", start_pos=10)], dice_rolls=[3, 3], seed=0)
    movers: list[int] = []
    game.engine.on_event_processed = (
        lambda _e, event: movers.append(event.target_racer_idx) if isinstance(event, PostMoveEvent) else None
    )

    game.run_turn()

    assert movers == [0, 1]
    assert [r.position for r in game.state.racers] == [3, 13]


def test_weremouth_passing_null_does_not_eliminate_it():
    # Passing <NULL> strips the passer at once, so the fresh W.E.R.E.M.O.U.T.H. has no power left.
    game = GameScenario(
        [RacerConfig(0, "BiteMark"), RacerConfig(1, "Null", start_pos=1), plain(2, 20)],
        dice_rolls=[2],
        seed=0,
    )

    game.run_turn()

    assert game.get_racer(0).position == 2
    assert game.get_racer(1).eliminated is False


def test_cheatah_setting_a_six_is_not_a_roll_for_party_pooper():
    for seed in range(20):
        game = GameScenario(
            [RacerConfig(0, "Cheatah", agent=BaselineAgent()), RacerConfig(1, "PartyPooper", start_pos=10)],
            dice_rolls=[1],
            seed=seed,
        )
        game.run_turn()
        assert game.get_racer(0).position in {0, 6}
        assert game.get_racer(1).position == 10


def test_streaker_scores_when_passing_on_any_move_once_per_move():
    # Printed card: "When I pass any racers, I get 1 point." (not only the main move)
    game = GameScenario([RacerConfig(0, "Streaker"), plain(1, 2), plain(2, 3)], dice_rolls=[1], seed=0)
    game.engine.push_event(
        MoveCmdEvent(target_racer_idx=0, distance=4, source="System", phase=Phase.SYSTEM, responsible_racer_idx=None),
    )

    game.run_turn()

    assert game.get_racer(0).position == 5
    assert game.get_racer(0).victory_points == 1  # two racers passed in one move: still 1 point


class AlwaysSwap(BaselineAgent):
    def make_boolean_decision(self, engine, ctx):
        return True


def swap_meet_game(agent):
    from magsim.engine.board import BOARD_DEFINITIONS

    board = BOARD_DEFINITIONS["TwistyTwirl"]()
    board.forced_twists = ["Swap Meet"]
    racers = [RacerConfig(0, "Centaur", start_pos=13, agent=agent), RacerConfig(1, "Gunk", start_pos=3, agent=agent)]
    game = GameScenario(racers, dice_rolls=[2], board=board, seed=7)
    game.state.racer_pool = frozenset({"Centaur", "Gunk", "Blimp", "Coach", "Hare", "Legs"})
    return game


def test_swap_meet_lets_every_player_take_the_racer_they_drew():
    game = swap_meet_game(AlwaysSwap())
    vp_before = [r.victory_points for r in game.state.racers]

    game.run_turn()  # Centaur (2 - 1 for Gunk) crosses the twist after 13

    names = [r.name for r in game.state.racers]
    assert game.state.board.twists == ["Swap Meet"]
    assert "Centaur" not in names and "Gunk" not in names
    assert set(names) <= {"Blimp", "Coach", "Hare", "Legs"}
    assert [r.position for r in game.state.racers] == [14, 3]  # swapped racers keep their spaces
    assert [r.victory_points for r in game.state.racers] == vp_before
    for racer in game.state.racers:  # each new racer has exactly its own powers
        from magsim.core.registry import RACER_ABILITIES

        assert {a.name for a in racer.active_abilities} == RACER_ABILITIES[racer.name]


def test_swap_meet_can_be_declined():
    game = swap_meet_game(BaselineAgent())

    game.run_turn()

    assert [r.name for r in game.state.racers] == ["Centaur", "Gunk"]


class PickFirst(BaselineAgent):
    def make_selection_decision(self, engine, ctx):
        return ctx.options[0] if ctx.options else None


def switcharoo_game(other_pos: int, agent0=None):
    agents = [agent0 or PickFirst(), BaselineAgent(), BaselineAgent()]
    racers = [
        RacerConfig(0, "Switcharoo", agent=agents[0]),
        RacerConfig(1, "Centaur", abilities=set(), start_pos=other_pos, agent=agents[1]),
        RacerConfig(2, "Centaur", abilities=set(), start_pos=20, agent=agents[2]),
    ]
    return GameScenario(racers, dice_rolls=[3], seed=0), agents


def test_switcharoo_trades_players_when_ending_within_one_space():
    game, agents = switcharoo_game(other_pos=4)
    game.get_racer(0).victory_points = 2

    game.run_turn()  # Switcharoo ends on 3, one space behind racer 1

    assert game.state.controllers == {0: 1, 1: 0}
    assert game.engine.get_agent(0) is agents[1]  # the other player now runs Switcharoo
    assert game.engine.get_agent(1) is agents[0]
    assert game.engine.get_agent(2) is agents[2]
    # tokens stay put; the points already earned stay with their players
    assert [r.position for r in game.state.racers] == [3, 4, 20]
    assert [r.victory_points for r in game.state.racers] == [0, 2, 0]


def test_switcharoo_counts_the_same_space_and_the_space_behind():
    for other_pos in (2, 3):
        game, _ = switcharoo_game(other_pos=other_pos)
        game.run_turn()
        assert game.state.controllers == {0: 1, 1: 0}


def test_switcharoo_needs_a_racer_within_one_space():
    game, _ = switcharoo_game(other_pos=5)
    game.run_turn()
    assert game.state.controllers == {}


def test_switcharoo_trade_is_optional():
    game, _ = switcharoo_game(other_pos=4, agent0=BaselineAgent())
    game.state.racers[1].position = 2  # behind: the baseline bot keeps its racer
    game.run_turn()
    assert game.state.controllers == {}
