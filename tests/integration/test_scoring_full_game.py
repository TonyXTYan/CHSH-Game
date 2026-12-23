"""Play whole games with a known strategy and check the scores the dashboard shows."""
import pytest

import src.sockets.dashboard as dashboard
from src.state import state

pytestmark = pytest.mark.integration

# Enough rounds to ask every pair of questions the same number of times
ROUNDS = {'simplified': 16, 'classic': 32, 'aqmjoe': 32}


def score(host, pair, theme, mode, strategy):
    """Play a full game. ``strategy`` maps a question to an answer."""
    host.emit('set_theme_and_mode', {'theme': theme, 'mode': mode})
    host.emit('start_game')
    for _ in range(ROUNDS[mode]):
        for player in pair:
            player.received('new_question')
            assert player.answer(strategy(player.question['item'])) == []
    dashboard.force_clear_all_caches()
    team = next(team for team in dashboard.get_all_teams() if team['team_name'] == 'Pair')
    assert team['min_stats_sig']  # Every pair was asked often enough for the awards
    return team


def test_aqm_joe_perfect_strategy_scores_100_percent(host, pair):
    # Always Red and always Carrots
    team = score(host, pair, 'aqmjoe', 'aqmjoe', lambda item: False)
    assert team['correlation_stats']['trace_average_statistic'] == pytest.approx(1)


def test_aqm_joe_always_green_and_peas_fails_every_food_pair(host, pair):
    team = score(host, pair, 'aqmjoe', 'aqmjoe', lambda item: True)
    labels = team['correlation_labels']
    for p1_item, row in zip(labels, team['new_matrix']):
        for p2_item, (successes, total) in zip(labels, row):
            assert total == 2
            if {p1_item, p2_item} <= {'X', 'Y'}:
                assert successes == 0
            elif {p1_item, p2_item} & {'X', 'Y'}:
                assert successes == 2


@pytest.mark.parametrize('answer', [True, False])
def test_simplified_same_answer_scores_the_classical_limit(host, pair, answer):
    # Matching answers win every pair except B with Y
    team = score(host, pair, 'food', 'simplified', lambda item: answer)
    assert team['correlation_stats']['trace_average_statistic'] == pytest.approx(0.75)


@pytest.mark.parametrize('strategy,chsh', [
    (lambda item: True, 2),
    (lambda item: item in 'AB', -2),
])
def test_classic_chsh_reaches_the_classical_limit(host, pair, strategy, chsh):
    team = score(host, pair, 'classic', 'classic', strategy)
    stats = team['correlation_stats']
    assert stats['trace_average_statistic'] == pytest.approx(1)  # Same question, same answer
    assert stats['cross_term_combination_statistic'] == pytest.approx(chsh)


@pytest.mark.parametrize('theme,mode', [('food', 'simplified'), ('aqmjoe', 'aqmjoe'), ('classic', 'classic')])
def test_the_awards_wait_until_the_last_required_round_is_answered(host, pair, theme, mode):
    def get_team():
        return next(team for team in dashboard.get_all_teams() if team['team_name'] == 'Pair')

    def answer(player):
        player.received('new_question')
        assert player.answer(False) == []

    host.emit('set_theme_and_mode', {'theme': theme, 'mode': mode})
    host.emit('start_game')
    for _ in range(ROUNDS[mode] - 1):
        for player in pair:
            answer(player)
    # The last question has been asked, and then answered by one of the two players
    assert not get_team()['min_stats_sig']
    answer(pair[0])
    assert not get_team()['min_stats_sig']
    host.emit('end_game')
    assert not host.received('final_scores_changed')[-1]['final_scores']['enough_rounds']
    host.emit('continue_game')

    answer(pair[1])

    assert get_team()['min_stats_sig']
    host.emit('end_game')
    assert host.received('final_scores_changed')[-1]['final_scores']['enough_rounds']


def test_changing_mode_rescores_the_rounds_already_played(host, pair):
    team = score(host, pair, 'aqmjoe', 'aqmjoe', lambda item: False)
    assert team['correlation_stats'] == team['new_stats']

    host.emit('set_theme_and_mode', {'theme': 'classic', 'mode': 'classic'})

    team = next(team for team in dashboard.get_all_teams() if team['team_name'] == 'Pair')
    assert state.game_mode == team['game_mode'] == 'classic'
    assert team['correlation_stats'] == team['classic_stats']
