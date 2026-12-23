"""Check the dashboard's statistics against results known from physics, not against the server's own formulas.

Each test saves the rounds of a team whose strategy has a known outcome, then reads the scores the way the dashboard does.
The expected values come from the README's quantum state and angles, Bell's theorem, or sums worked out by hand.
"""
import itertools
import math

import pytest

import src.sockets.dashboard as dashboard
from src.final_scores import build_final_scores
from src.models.quiz_models import Answers, ItemEnum, PairQuestionRounds, Teams, db
from src.state import state

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures('clean_game')]

ITEMS = 'ABXY'
ALL_PAIRS = list(itertools.product(ITEMS, repeat=2))
CROSS_PAIRS = list(itertools.product('AB', 'XY'))  # The questions of simplified mode
QUANTUM_LIMIT = 2 * math.sqrt(2)
ANSWERS = (True, False)


def score(teams, mode='classic'):
    """The dashboard's data for {team name: rounds}. A round is (question 1, question 2, answer 1, answer 2)."""
    state.game_mode = mode
    for name, rounds in teams.items():
        team = Teams(team_name=name, player1_session_id=f'{name} 1', player2_session_id=f'{name} 2')
        db.session.add(team)
        db.session.flush()
        saved = [PairQuestionRounds(team_id=team.team_id, round_number_for_team=number,
                                    player1_item=ItemEnum(item1), player2_item=ItemEnum(item2))
                 for number, (item1, item2, _, _) in enumerate(rounds, 1)]
        db.session.add_all(saved)
        db.session.flush()
        db.session.add_all(
            Answers(team_id=team.team_id, question_round_id=row.round_id, player_slot=slot + 1,
                    player_session_id=f'{name} {slot + 1}', assigned_item=ItemEnum(played[slot]),
                    response_value=played[slot + 2])
            for row, played in zip(saved, rounds) for slot in (0, 1))
    db.session.commit()
    dashboard.force_clear_all_caches()
    scored = {team['team_name']: team for team in dashboard.get_all_teams()}
    assert scored.keys() == teams.keys()
    return scored


def score_one(rounds, mode='classic'):
    return score({'Team': rounds}, mode)['Team']


def get_chsh(team):
    return team['classic_stats']['cross_term_combination_statistic']


def get_success_rate(team):
    return team['new_stats']['trace_average_statistic']


def play_plans(pairs):
    """Every way two players can agree their answers in advance, each played once on all the question pairs."""
    plans = [dict(zip(ITEMS, answers)) for answers in itertools.product(ANSWERS, repeat=4)]
    return {f'{i}-{j}': [(item1, item2, plan1[item1], plan2[item2]) for item1, item2 in pairs]
            for (i, plan1), (j, plan2) in itertools.product(enumerate(plans), repeat=2)}


# --- Quantum mechanics from the README, for players who each measure one half of an entangled pair ---

def get_outcomes(state_vector, basis1, basis2):
    """The Born rule: {(answer 1, answer 2): probability}. A basis maps each answer to a real unit vector."""
    return {(answer1, answer2): sum(state_vector[i][j] * basis1[answer1][i] * basis2[answer2][j]
                                    for i in (0, 1) for j in (0, 1)) ** 2
            for answer1, answer2 in itertools.product(ANSWERS, repeat=2)}


def play_quantum(state_vector, bases, pairs, repeats):
    """Rounds in which each outcome comes up as often as quantum mechanics predicts, to the nearest round."""
    rounds = []
    for item1, item2 in pairs:
        for answers, probability in get_outcomes(state_vector, bases[item1], bases[item2]).items():
            rounds += [(item1, item2, *answers)] * round(probability * repeats)
    assert len(rounds) == len(pairs) * repeats
    return rounds


BELL_STATE = [[1 / math.sqrt(2), 0], [0, 1 / math.sqrt(2)]]
ANGLES = {'A': 0, 'B': math.pi / 2, 'X': math.pi / 4, 'Y': -math.pi / 4}
# The +1 and -1 eigenvectors of cos(angle) sigma_z + sin(angle) sigma_x
BELL_BASES = {item: {True: (math.cos(angle / 2), math.sin(angle / 2)),
                     False: (-math.sin(angle / 2), math.cos(angle / 2))} for item, angle in ANGLES.items()}
REPEATS = 164  # Of each question pair. With this number, rounding to whole rounds changes CHSH by only 0.001


def test_no_agreed_plan_beats_the_classical_limit():
    """Bell's theorem: whatever two players agree in advance, CHSH stays between -2 and 2."""
    teams = score(play_plans(ALL_PAIRS)).values()

    assert len(teams) == 256
    values = {round(get_chsh(team), 9) for team in teams}
    assert (min(values), max(values)) == (-2, 2)
    # The same statistic, averaged over the two orders of each question pair
    averages = {round(team['classic_stats']['chsh_value_statistic'], 9) for team in teams}
    assert (min(averages), max(averages)) == (-2, 2)


def test_no_agreed_plan_wins_more_than_three_quarters_in_simplified_mode():
    rates = {get_success_rate(team) for team in score(play_plans(CROSS_PAIRS), 'simplified').values()}
    assert rates == {0.25, 0.75}


def test_entangled_players_reach_the_quantum_limit():
    team = score_one(play_quantum(BELL_STATE, BELL_BASES, ALL_PAIRS, REPEATS))

    assert get_chsh(team) == pytest.approx(QUANTUM_LIMIT, abs=0.002)
    # Partners who get the same question always agree, and say True half of the time
    assert team['classic_stats']['trace_average_statistic'] == pytest.approx(1)
    assert team['classic_stats']['same_item_balance'] == pytest.approx(1)
    for i, item1 in enumerate(ITEMS):
        for j, item2 in enumerate(ITEMS):
            total, count = team['classic_matrix'][i][j]
            assert count == REPEATS
            assert total / count == pytest.approx(math.cos(ANGLES[item1] - ANGLES[item2]), abs=0.0005)


def test_entangled_players_win_85_percent_in_simplified_mode():
    team = score_one(play_quantum(BELL_STATE, BELL_BASES, CROSS_PAIRS, REPEATS), 'simplified')
    assert get_success_rate(team) == pytest.approx(math.cos(math.pi / 8) ** 2, abs=0.001)
    # Each win adds 1 to a correlation and each loss takes 1 away, so CHSH = 4 (2 x success rate - 1)
    assert get_chsh(team) == pytest.approx(4 * (2 * get_success_rate(team) - 1))


def test_partners_who_break_the_rules_reach_four():
    """Only players who know each other's question can win every round, which gives CHSH = 4."""
    team = score_one([(item1, item2, True, {item1, item2} != {'B', 'Y'}) for item1, item2 in ALL_PAIRS])
    assert get_chsh(team) == pytest.approx(4)
    assert team['new_stats']['cross_term_combination_statistic'] == pytest.approx(1)


def test_chsh_of_uneven_rounds_worked_out_by_hand():
    rounds = (
        [('A', 'X', True, True)] * 2 + [('X', 'A', True, False)]      # E(A,X) = (2 - 1) / 3 = 1/3
        + [('A', 'Y', False, False)] * 3 + [('Y', 'A', False, True)]  # E(A,Y) = (3 - 1) / 4 = 1/2
        + [('B', 'X', True, True)]                                    # E(B,X) = 1
        + [('Y', 'B', True, False)] * 4 + [('B', 'Y', True, True)]    # E(B,Y) = (1 - 4) / 5 = -3/5
        + [('A', 'A', True, True), ('A', 'A', True, False)]           # Not part of CHSH
    )
    stats = score_one(rounds)['classic_stats']

    assert stats['cross_term_combination_statistic'] == pytest.approx(1 / 3 + 1 / 2 + 1 + 3 / 5)
    assert stats['cross_term_combination_statistic_uncertainty'] == pytest.approx(
        math.sqrt(1 / 3 + 1 / 4 + 1 + 1 / 5))


def test_uncertainty_is_the_real_spread_of_players_who_guess():
    """Score every possible game of guessing. The spread of the results must equal the ± that the dashboard shows."""
    games = {
        str(number): [(item1, item2, True, answer) for (item1, item2), answer in zip(CROSS_PAIRS * 2, answers)]
        for number, answers in enumerate(itertools.product(ANSWERS, repeat=8))
    }
    teams = score(games).values()

    values = [get_chsh(team) for team in teams]
    assert sum(values) / len(values) == pytest.approx(0)
    spread = math.sqrt(sum(value ** 2 for value in values) / len(values))
    for team in teams:
        assert team['classic_stats']['cross_term_combination_statistic_uncertainty'] == pytest.approx(spread)

    # The normalized score adds 1 for a win and takes 1 away for a loss, then divides by the number of rounds
    values = [team['new_stats']['chsh_value_statistic'] for team in teams]
    spread = math.sqrt(sum(value ** 2 for value in values) / len(values))
    for team in teams:
        assert team['new_stats']['chsh_value_statistic_uncertainty'] == pytest.approx(spread)


def test_success_uncertainty_worked_out_by_hand():
    # Always True loses the 5 rounds of B with Y and wins the other 15: sqrt(3/4 x 1/4 / 20)
    team = score_one([(*pair, True, True) for pair in CROSS_PAIRS * 5], 'simplified')
    assert get_success_rate(team) == pytest.approx(0.75)
    assert team['new_stats']['trace_average_statistic_uncertainty'] == pytest.approx(math.sqrt(3 / 320))


def test_uncertainty_is_unknown_until_every_pair_was_asked():
    team = score_one([(*pair, True, True) for pair in CROSS_PAIRS if pair != ('B', 'Y')])
    assert get_chsh(team) == pytest.approx(3)
    assert team['classic_stats']['cross_term_combination_statistic_uncertainty'] is None


@pytest.mark.parametrize('partner_agrees,trace', [
    ([True, True], 1), ([False, False], 1), ([True, False], 0)], ids=['agree', 'disagree', 'half'])
def test_the_trace_is_shown_without_its_sign(partner_agrees, trace):
    team = score_one([(item, item, True, answer) for item in ITEMS for answer in partner_agrees])
    assert team['classic_stats']['trace_average_statistic'] == pytest.approx(trace)


def test_a_plan_that_changes_every_round_is_balanced():
    """The README's best human strategy: T, T, T, F in even rounds and the opposite in odd rounds."""
    plan = {'A': True, 'B': True, 'X': True, 'Y': False}
    stats = score_one([(item1, item2, plan[item1] ^ flip, plan[item2] ^ flip)
                       for item1, item2 in ALL_PAIRS for flip in (False, True)])['classic_stats']
    assert stats['trace_average_statistic'] == pytest.approx(1)
    assert stats['same_item_balance'] == pytest.approx(1)
    assert get_chsh({'classic_stats': stats}) == pytest.approx(2)


# --- AQM Joe: the README's state (|c,p> + |p,c> - |c,c>) / sqrt(3), written in the basis (carrots, peas) ---

JOE_STATE = [[-1 / math.sqrt(3), 1 / math.sqrt(3)], [1 / math.sqrt(3), 0]]
FOOD = {True: (0, 1), False: (1, 0)}  # True is peas
COLOR = {True: (1 / math.sqrt(2), 1 / math.sqrt(2)), False: (-1 / math.sqrt(2), 1 / math.sqrt(2))}  # True is green
JOE_BASES = {'A': COLOR, 'B': COLOR, 'X': FOOD, 'Y': FOOD}


def test_the_aqm_joe_state_keeps_the_promises_of_the_game():
    """Entangled players never both say Peas, and Green always comes with Peas."""
    # Every probability is a multiple of 1/12, so 12 rounds of each pair match quantum mechanics exactly
    rounds = play_quantum(JOE_STATE, JOE_BASES, ALL_PAIRS, 12)
    # Rounds with one color and one food, in which the color was Green
    green = [(item1, item2, answer1, answer2) for item1, item2, answer1, answer2 in rounds
             if (item1 in 'AB') != (item2 in 'AB') and (answer1 if item1 in 'AB' else answer2)]
    assert len(green) == 16
    teams = score({'Quantum': rounds, 'Green': green}, 'aqmjoe')

    for i, j in itertools.product((2, 3), repeat=2):
        assert tuple(teams['Quantum']['new_matrix'][i][j]) == (12, 12)
    assert get_success_rate(teams['Green']) == 1


def test_players_who_plan_ahead_never_both_say_green_in_aqm_joe():
    """Hardy's paradox: plans that keep every promise rule out Green with Green, which entangled players do say."""
    games = play_plans(ALL_PAIRS)
    perfect = [name for name, team in score(games, 'aqmjoe').items() if get_success_rate(team) == 1]

    assert perfect
    for name in perfect:
        for item1, item2, answer1, answer2 in games[name]:
            assert not ({item1, item2} <= {'A', 'B'} and answer1 and answer2)
    assert get_outcomes(JOE_STATE, COLOR, COLOR)[True, True] == pytest.approx(1 / 12)


def test_a_quantum_team_wins_the_leaderboard():
    plan = [(*pair, True, True) for pair in CROSS_PAIRS * REPEATS]
    quantum = play_quantum(BELL_STATE, BELL_BASES, CROSS_PAIRS, REPEATS)
    teams = score({'Classical': plan, 'Quantum': quantum})

    for mode in ('classic', 'simplified'):
        ranking = build_final_scores(list(teams.values()), mode)['teams']
        assert [(team['team_name'], team['place']) for team in ranking] == [('Quantum', 1), ('Classical', 2)]
