from typing import Callable
import pytest
from magsim.core.state import GameRules
from magsim.engine.board import Board
from magsim.engine.scenario import GameScenario, RacerConfig

DEFAULT_TEST_SEED = 0


@pytest.fixture
def scenario() -> Callable[..., GameScenario]:
    """Factory fixture to create scenarios.

    Dice are scripted; every other random choice (twist draws, Egg's draw) uses a fixed default seed
    so tests are reproducible.
    """

    def _builder(racers_config: list[RacerConfig], dice_rolls: list[int], board: Board | None = None, rules: GameRules | None = None, seed: int | None = DEFAULT_TEST_SEED) -> GameScenario:
        return GameScenario(racers_config, dice_rolls, board, rules, seed)

    return _builder


# Tests copied from upstream magsim (MIT) whose rule differs on purpose in the
# online game. Each one documents the reason instead of being edited.
ONLINE_RULE_DIFFERENCES = {
    "test_copycat_upstream.py::test_copycat_basic_ability_gain":
        "online: choosing whom to copy counts as a power use, so Scoocher reacts",
    "test_copycat_upstream.py::test_copycat_copies_party_pull_and_triggers_scoocher":
        "online: choosing whom to copy counts as a power use, so Scoocher reacts",
    "test_duelist_upstream.py::test_duelist_multiple_targets":
        "online: a racer leaving the Duelist's space does not start a new duel",
    "test_twin.py::test_twin_draws_from_weighted_winners":
        "online: Twin copies the real previous winners, not simulated races",
    "test_twin.py::test_twin_copied_racer_removed_from_pool":
        "online: Twin copies the real previous winners, not simulated races",
    "test_streaker.py::test_streaker_ignores_passes_during_non_main_move":
        "printed card: Streaker scores when passing racers on any move, not only the main move",
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        key = f"{item.path.name}::{item.name}"
        if key in ONLINE_RULE_DIFFERENCES:
            item.add_marker(pytest.mark.skip(reason=ONLINE_RULE_DIFFERENCES[key]))
