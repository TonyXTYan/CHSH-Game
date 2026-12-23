"""The host highlights AQM Joe teams that both answered Green and never missed."""
from itertools import product

import pytest

from src.sockets.dashboard import _is_aqmjoe_success, get_all_teams

pytestmark = pytest.mark.integration
COLORS = ('A', 'B')
ENOUGH_ROUNDS = 32  # The server asks each of the 16 pairs twice first


def play(pair, answer_colors, rounds=ENOUGH_ROUNDS):
    """Red and Carrots, except that ``answer_colors`` gives both answers to two colors."""
    for _ in range(rounds):
        for player in pair:
            player.received('new_question')
        two_colors = all(player.question['item'] in COLORS for player in pair)
        for player, answer in zip(pair, answer_colors if two_colors else (False, False)):
            assert player.answer(answer) == []


def end_and_get_team(host):
    host.emit('end_game')
    return host.received('final_scores_changed')[-1]['final_scores']['teams'][0]


def test_a_team_with_green_green_and_no_miss_has_the_sign(host, pair):
    host.emit('start_game')
    play(pair, (True, True), ENOUGH_ROUNDS - 2)  # The question that is still open counts as asked
    assert not get_all_teams()[0]['quantum_sign']
    play(pair, (True, True), 2)

    team = end_and_get_team(host)

    assert team['quantum_sign']
    assert team['green_green_rounds'] == 8  # Two each of AA, AB, BA and BB


@pytest.mark.parametrize('answers', [(False, False), (True, False)])
def test_a_perfect_team_without_green_green_has_no_sign(host, pair, answers):
    host.emit('start_game')
    play(pair, answers)
    team = end_and_get_team(host)
    assert team['scored'] == team['total'] == ENOUGH_ROUNDS
    assert team['green_green_rounds'] == 0
    assert not team['quantum_sign']


def test_one_miss_removes_the_sign(host, pair):
    host.emit('start_game')
    play(pair, (True, True))
    while True:
        for player in pair:
            player.received('new_question')
        two_foods = all(player.question['item'] not in COLORS for player in pair)
        for player in pair:
            assert player.answer(two_foods) == []
        if two_foods:  # Peas with Peas
            break
    assert not end_and_get_team(host)['quantum_sign']


def test_no_plan_gets_green_green_without_an_equal_risk_of_a_miss():
    """The reason that n of these rounds without a miss happen at most 1 time in 2**n."""
    pairs = list(product('ABXY', repeat=2))
    plans = [dict(zip('ABXY', answers)) for answers in product((True, False), repeat=4)]
    for first, second in product(plans, repeat=2):
        green_green = sum(i in COLORS and j in COLORS and first[i] and second[j] for i, j in pairs)
        misses = sum(not _is_aqmjoe_success(i, j, first[i], second[j]) for i, j in pairs)
        assert green_green <= misses


def test_every_dashboard_follows_the_host(connect, host, pair):
    viewer = connect('dashboard_join', {'view_only': True})
    assert viewer.received('connection_established')[0]['highlight_quantum'] is False
    pair[0].get_received()

    host.emit('set_quantum_highlight', {'enabled': True})

    assert host.received('quantum_highlight_changed') == viewer.received('quantum_highlight_changed') == [{'enabled': True}]
    assert pair[0].received('quantum_highlight_changed') == []
    assert connect().received('connection_established')[0]['highlight_quantum'] is True


@pytest.mark.parametrize('data', [None, {}, {'enabled': 'yes'}])
def test_bad_values_are_refused(host, data):
    host.emit('set_quantum_highlight', data)
    assert host.received('error')


def test_players_cannot_turn_it_on(pair):
    pair[0].emit('set_quantum_highlight', {'enabled': True})
    assert pair[0].received('error')
