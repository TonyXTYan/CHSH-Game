"""Ranks the teams for the final leaderboard."""
from fractions import Fraction
from typing import Any, Dict, List

from src.game_logic import get_effective_combo_repeats

ITEMS = 'ABXY'
# The kinds of question pair that score by different rules. The pages turn these names into words.
AQMJOE_KINDS = ('color_food', 'food_food', 'color_color')
OTHER_KINDS = ('different', 'same')

def _get_kind(first: str, second: str, mode: str) -> str:
    if mode == 'aqmjoe':
        food_count = (first in 'XY') + (second in 'XY')
        return ('color_color', 'color_food', 'food_food')[food_count]
    return 'different' if {first, second} == {'B', 'Y'} else 'same'

def _has_enough_rounds(team: Dict[str, Any], mode: str) -> bool:
    """The dashboard's rule for the trophy, which also holds for a team whose players have all left."""
    if team['min_stats_sig']:
        return True
    pairs = [(i, j) for i in ((0, 1) if mode == 'simplified' else range(4))
             for j in ((2, 3) if mode == 'simplified' else range(4))]
    return all(team['new_matrix'][i][j][1] >= get_effective_combo_repeats(mode) for i, j in pairs)

def has_quantum_sign(team: Dict[str, Any], mode: str) -> bool:
    """Whether an AQM Joe team has both answered Green, after enough rounds and without a single miss.

    An agreed plan that lets both say Green is at least as likely to miss in each round, because it must also say
    Green with Carrots or Peas with Peas. So without quantum help, a team gets n of these rounds before its first miss
    at most 1 time in 2**n. The state in the README gets one in 1 of 12 two-color rounds, and never misses.
    """
    return (mode == 'aqmjoe' and team['green_green_rounds'] > 0 and _has_enough_rounds(team, mode)
            and all(scored == total for row in team['new_matrix'] for scored, total in row))

def build_final_scores(teams: List[Dict[str, Any]], mode: str) -> Dict[str, Any]:
    """Rank teams from their dashboard data. Tied teams share a place, and a team with too few rounds has none.

    If no team has enough rounds, as in a short demo, every team that finished at least half as many rounds
    as the busiest team is ranked, and ``enough_rounds`` is false.
    """
    results = []
    for team in teams:
        kinds = {kind: [0, 0] for kind in (AQMJOE_KINDS if mode == 'aqmjoe' else OTHER_KINDS)}
        for i, first in enumerate(ITEMS):
            for j, second in enumerate(ITEMS):
                scored, total = team['new_matrix'][i][j]
                kind = kinds[_get_kind(first, second, mode)]
                kind[0] += scored
                kind[1] += total
        scored, total = (sum(column) for column in zip(*kinds.values()))
        if total == 0:
            continue
        results.append({
            'team_name': team['team_name'],
            'place': None,
            # Rounded, so that rounding errors in the sum do not break a tie
            'chsh': round(team['classic_stats']['cross_term_combination_statistic'], 6),
            'scored': scored,
            'total': total,
            'green_green_rounds': team['green_green_rounds'],
            'quantum_sign': team['quantum_sign'],
            'kinds': [{'kind': name, 'scored': kind[0], 'total': kind[1]} for name, kind in kinds.items() if kind[1]],
        })

    eligible = {team['team_name'] for team in teams if _has_enough_rounds(team, mode)}
    enough_rounds = any(result['team_name'] in eligible for result in results)
    most_rounds = max((result['total'] for result in results), default=0)

    def get_score(result):
        return result['chsh'] if mode == 'classic' else Fraction(result['scored'], result['total'])

    def is_ranked(result):
        return result['team_name'] in eligible if enough_rounds else result['total'] * 2 >= most_rounds

    results.sort(key=lambda result: result['team_name'].lower())
    ranked = sorted(filter(is_ranked, results), key=get_score, reverse=True)
    scores = [get_score(result) for result in ranked]
    for result in ranked:
        result['place'] = scores.index(get_score(result)) + 1
    return {
        'mode': mode,
        'enough_rounds': enough_rounds,
        'teams': ranked + [result for result in results if result['place'] is None],
    }
