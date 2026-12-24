from magsim.engine.scenario import GameScenario, RacerConfig


def _mastermind_ability(scenario: GameScenario):
    racer = scenario.engine.get_racer(0)
    return next(a for a in racer.active_abilities if a.name == "MastermindPredict")


def test_mastermind_may_predict_itself():
    from magsim.core.agent import SelectionDecisionContext

    scenario = GameScenario(
        [RacerConfig(0, "Mastermind", start_pos=0), RacerConfig(1, "Banana", start_pos=0)],
        dice_rolls=[1],
    )
    seen: list[list[int]] = []
    ability = _mastermind_ability(scenario)
    original = scenario.engine.get_agent(0).make_selection_decision

    def spy(engine, ctx: SelectionDecisionContext):
        seen.append([racer.idx for racer in ctx.options])
        return original(engine, ctx)

    scenario.engine.get_agent(0).make_selection_decision = spy
    scenario.run_turn()

    assert ability.prediction is not None
    assert 0 in seen[0], "Mastermind must be able to pick itself"


def test_correct_self_prediction_pays_first_and_second_place():
    scenario = GameScenario(
        [RacerConfig(0, "Mastermind", start_pos=27), RacerConfig(1, "Banana", start_pos=0)],
        dice_rolls=[6],
    )
    ability = _mastermind_ability(scenario)
    ability.prediction = scenario.engine.get_racer(0)

    scenario.run_turn()

    mastermind = scenario.engine.get_racer(0)
    first, second = scenario.engine.state.rules.winner_vp[:2]
    assert mastermind.finish_position == 1
    assert mastermind.victory_points == first + second
    assert not scenario.engine.state.race_active
    assert not scenario.engine.get_racer(1).finished
