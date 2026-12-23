"""The ranking behind the final leaderboard."""
import pytest

from src.final_scores import build_final_scores, has_quantum_sign

ITEMS = 'ABXY'


def team(name, rounds, enough=True, chsh=0.0):
    """``rounds`` maps a pair such as 'AX' to (scored, total)."""
    return {
        'team_name': name,
        'min_stats_sig': enough,
        'new_matrix': [[rounds.get(i + j, (0, 0)) for j in ITEMS] for i in ITEMS],
        'classic_stats': {'cross_term_combination_statistic': chsh},
        'green_green_rounds': 0,
        'quantum_sign': False,
    }


def places(scores):
    return [(result['team_name'], result['place']) for result in scores['teams']]


def test_tied_teams_share_a_place_and_the_next_place_is_skipped():
    scores = build_final_scores([
        team('Last', {'AX': (1, 4)}), team('b', {'AX': (3, 4)}), team('A', {'AX': (6, 8)}), team('Top', {'AX': (4, 4)}),
    ], 'aqmjoe')
    assert places(scores) == [('Top', 1), ('A', 2), ('b', 2), ('Last', 4)]
    assert scores['enough_rounds']


def test_a_team_with_too_few_rounds_is_not_ranked():
    scores = build_final_scores([
        team('Lucky', {'AX': (2, 2)}, enough=False), team('Steady', {'AX': (20, 32)}), team('Idle', {}, enough=False),
    ], 'aqmjoe')
    assert places(scores) == [('Steady', 1), ('Lucky', None)]


def test_a_short_game_ranks_teams_that_kept_up():
    scores = build_final_scores([
        team('Slow', {'AX': (4, 4)}, enough=False), team('Half', {'AX': (5, 5)}, enough=False),
        team('Busy', {'AX': (9, 10)}, enough=False),
    ], 'aqmjoe')
    assert places(scores) == [('Half', 1), ('Busy', 2), ('Slow', None)]
    assert not scores['enough_rounds']


@pytest.mark.parametrize('mode,pairs,repeats', [
    ('aqmjoe', [i + j for i in ITEMS for j in ITEMS], 2),
    ('simplified', ['AX', 'AY', 'BX', 'BY'], 4),
])
def test_a_team_that_left_after_a_full_game_is_ranked(mode, pairs, repeats):
    # The dashboard's min_stats_sig is false once both players have gone
    full = team('Gone', {pair: (1, repeats) for pair in pairs}, enough=False)
    short = team('Short', {pair: (1, repeats) for pair in pairs[1:]}, enough=False)
    assert places(build_final_scores([full, short], mode)) == [('Gone', 1), ('Short', None)]


def test_classic_mode_ranks_by_chsh():
    scores = build_final_scores([
        team('Low', {'AX': (4, 4)}, chsh=-2.0), team('High', {'AX': (1, 4)}, chsh=2.0),
        team('Same', {'AX': (1, 4)}, chsh=2.0 + 1e-12),
    ], 'classic')
    assert places(scores) == [('High', 1), ('Same', 1), ('Low', 3)]


@pytest.mark.parametrize('mode,kinds', [
    ('aqmjoe', {'color_food': (3, 5), 'food_food': (1, 4), 'color_color': (2, 2)}),
    ('simplified', {'different': (3, 6), 'same': (3, 5)}),
])
def test_rounds_are_counted_by_kind(mode, kinds):
    rounds = {'AX': (1, 2), 'YB': (2, 3), 'BY': (0, 0), 'XX': (0, 1), 'YX': (1, 3), 'AB': (2, 2)}
    if mode == 'simplified':
        rounds = {'AX': (1, 2), 'BY': (1, 3), 'YB': (2, 3), 'BX': (2, 3)}
    result = build_final_scores([team('Team', rounds)], mode)['teams'][0]
    assert {kind['kind']: (kind['scored'], kind['total']) for kind in result['kinds']} == kinds
    assert result['scored'] == 6


def test_no_teams():
    assert build_final_scores([], 'aqmjoe') == {'mode': 'aqmjoe', 'enough_rounds': False, 'teams': []}


PERFECT = {i + j: (2, 2) for i in ITEMS for j in ITEMS}


@pytest.mark.parametrize('rounds,enough,green_green,mode,expected', [
    (PERFECT, True, 1, 'aqmjoe', True),
    (PERFECT, False, 1, 'aqmjoe', True),  # Both players left after enough rounds
    (PERFECT, True, 0, 'aqmjoe', False),  # Always Red and Carrots
    ({**PERFECT, 'XY': (1, 2)}, True, 3, 'aqmjoe', False),
    ({'AB': (2, 2)}, False, 2, 'aqmjoe', False),
    (PERFECT, True, 1, 'simplified', False),
])
def test_quantum_sign_needs_green_green_enough_rounds_and_no_miss(rounds, enough, green_green, mode, expected):
    assert has_quantum_sign({**team('Pair', rounds, enough), 'green_green_rounds': green_green}, mode) is expected
