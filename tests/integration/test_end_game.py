"""The host ends the game, and everyone sees the final scores."""
import pytest

from src.models.quiz_models import Answers
from src.state import state

pytestmark = pytest.mark.integration


def play(pair, rounds):
    """Always Red and Carrots, which always scores."""
    for _ in range(rounds):
        for player in pair:
            assert player.answer(False) == []


def final_scores(client):
    return client.received('final_scores_changed')[-1]['final_scores']


def test_everyone_gets_the_scores_and_answers_stop(connect, host, pair):
    viewer = connect('dashboard_join', {'view_only': True})
    host.emit('start_game')
    play(pair, 3)
    assert pair[0].answer(False) == []  # A round that only one player answered does not count

    host.emit('end_game')

    scores = final_scores(host)
    assert [(team['team_name'], team['place'], team['scored'], team['total']) for team in scores['teams']] == [('Pair', 1, 3, 3)]
    assert final_scores(viewer) == final_scores(pair[0]) == scores
    assert pair[1].answer(False) == [{'message': 'The game has ended.'}]
    assert Answers.query.count() == 7
    assert connect().received('connection_established')[0]['final_scores'] == scores


def test_carrying_on_keeps_every_answer(host, pair):
    host.emit('start_game')
    play(pair, 2)
    assert pair[0].answer(False) == []
    host.emit('end_game')
    pair[1].received('new_question')

    host.emit('continue_game')

    assert final_scores(host) is None
    assert pair[1].received('new_question') == []  # The question is still open
    assert pair[1].answer(False) == []
    play(pair, 1)
    host.emit('end_game')
    assert final_scores(host)['teams'][0]['total'] == 4


def test_ending_twice_or_before_the_start_changes_nothing(host, pair):
    host.emit('end_game')
    assert not state.game_ended
    host.emit('start_game')
    host.emit('end_game')
    host.get_received()
    host.emit('end_game')
    assert host.received('final_scores_changed') == []


def test_a_team_that_fills_up_after_the_end_plays_only_if_the_host_carries_on(connect, host, pair):
    host.emit('start_game')
    play(pair, 1)
    host.emit('end_game')
    pair[1].disconnect()
    pair[1] = connect('join_team', {'team_name': 'Pair'})
    new = [connect('create_team', {'team_name': 'New'}), connect('join_team', {'team_name': 'New'})]
    host.emit('start_game')
    assert host.received('error')
    for player in (pair[1], *new):
        assert player.received('new_question') == []

    host.emit('continue_game')

    for player in (pair[1], *new):
        assert len(player.received('new_question')) == 1
    pair[0].received('new_question')
    play(pair, 1)
    play(new, 1)


def test_a_new_game_clears_the_final_scores(connect, host, pair):
    host.emit('start_game')
    play(pair, 2)
    host.emit('end_game')
    connect('join_team', {'team_name': 'Pair'})

    host.emit('restart_game')

    assert final_scores(pair[0]) is None
    assert connect().received('connection_established')[0]['final_scores'] is None
    assert Answers.query.count() == 0
    host.emit('start_game')
    pair[1].received('new_question')
    assert pair[1].question['round_number'] == 1
    play(pair, 1)


def test_a_failure_leaves_the_game_running(host, pair, monkeypatch):
    host.emit('start_game')
    monkeypatch.setattr('src.sockets.dashboard.build_final_scores', lambda *args: 1 / 0)
    host.emit('end_game')
    assert host.received('error')
    play(pair, 1)
