"""What the host's buttons do to the players and to the other dashboards."""
import csv
import io

import pytest

import src.sockets.dashboard as dashboard
from src.config import app
from src.models.quiz_models import Answers, PairQuestionRounds, Teams, db
from src.state import state

pytestmark = pytest.mark.integration

CONTROL_EVENTS = [
    ('start_game',),
    ('pause_game',),
    ('restart_game',),
    ('toggle_game_mode',),
    ('change_game_theme', {'theme': 'food'}),
    ('set_theme_and_mode', {'theme': 'classic', 'mode': 'classic'}),
    ('change_game_look', {'look': 'clean-dark'}),
    ('end_game',),
    ('continue_game',),
]


def settings():
    return state.game_started, state.game_paused, state.game_mode, state.game_theme, state.game_look, state.game_ended


def play(pair, rounds, answers=(True, True)):
    for _ in range(rounds):
        for player, answer in zip(pair, answers):
            assert player.answer(answer) == []


@pytest.mark.parametrize('event', CONTROL_EVENTS, ids=lambda event: event[0])
def test_players_cannot_control_the_game(host, pair, event):
    host.emit('start_game')
    play(pair, 1)
    if event[0] == 'start_game':
        state.game_started = False
    if event[0] == 'continue_game':
        host.emit('end_game')
    before = settings()

    pair[0].emit(*event)

    assert settings() == before
    assert Answers.query.count() == 2


def test_start_asks_only_paired_teams(connect, host, pair):
    alone = connect('create_team', {'team_name': 'Alone'})

    host.emit('start_game')

    assert len(pair[0].received('new_question')) == 1
    assert len(pair[1].received('new_question')) == 1
    assert alone.received('new_question') == []

    partner = connect('join_team', {'team_name': 'Alone'})
    assert alone.received('new_question')[0]['round_number'] == 1
    assert partner.received('new_question')[0]['round_number'] == 1


def test_pause_refuses_answers_until_the_game_resumes(host, pair):
    host.emit('start_game')
    pair[0].get_received()
    pair[1].received('new_question')

    host.emit('pause_game')
    assert pair[1].received('game_state_update') == [{'paused': True}]
    assert pair[1].answer(True) == [{'message': 'Game is currently paused.'}]
    assert Answers.query.count() == 0

    host.emit('pause_game')
    assert pair[1].received('game_state_update') == [{'paused': False}]
    assert pair[1].answer(True) == []
    assert Answers.query.count() == 1


def test_reset_clears_scores_and_the_next_game_starts_from_round_one(connect, host, pair):
    second_host = connect('dashboard_join')
    host.emit('start_game')
    play(pair, 3)
    pair[0].received('new_question')
    stale_question = dict(pair[0].question)
    for client in (host, second_host, *pair):
        client.get_received()

    host.emit('restart_game')

    assert not state.game_started
    assert Answers.query.count() == PairQuestionRounds.query.count() == 0
    for player in pair:
        assert [message['name'] for message in player.get_received()] == ['game_reset', 'game_state_changed']
    for client in (host, second_host):
        messages = client.get_received()
        assert 'game_reset_complete' in [message['name'] for message in messages]
        updates = [message['args'][0] for message in messages if message['name'] == 'dashboard_update']
        assert updates[-1]['total_answers_count'] == 0
        assert updates[-1]['game_state']['started'] is False

    # An answer that was on its way during the reset
    pair[0].emit('submit_answer', {'round_id': stale_question['round_id'], 'item': stale_question['item'], 'answer': True})
    assert len(pair[0].received('error')) == 1
    assert Answers.query.count() == 0

    host.emit('start_game')
    assert pair[0].received('new_question')[0]['round_number'] == 1
    assert sum(state.active_teams['Pair']['combo_tracker'].values()) == 1
    play(pair, 1)
    team = next(team for team in dashboard.get_all_teams() if team['team_name'] == 'Pair')
    assert sum(total for row in team['new_matrix'] for _, total in row) == 1


def test_reset_keeps_teams_whose_players_left(host, pair, connect):
    gone = [connect('create_team', {'team_name': 'Gone'}), connect('join_team', {'team_name': 'Gone'})]
    host.emit('start_game')
    play(pair, 1)
    play(gone, 1)
    for client in gone:
        client.disconnect()

    host.emit('restart_game')

    assert {team['team_name']: team['is_active'] for team in dashboard.get_all_teams()} == {'Pair': True, 'Gone': False}
    assert Answers.query.count() == 0
    host.emit('start_game')
    play(pair, 1)
    assert Answers.query.count() == 2


def test_reset_without_teams_completes(host):
    host.emit('start_game')
    host.get_received()

    host.emit('restart_game')

    assert not state.game_started
    assert 'game_reset_complete' in [message['name'] for message in host.get_received()]


def test_failed_reset_keeps_the_scores_and_frees_the_button(host, pair, monkeypatch):
    host.emit('start_game')
    play(pair, 1)
    host.get_received()

    def fail():
        raise RuntimeError('database is locked')
    with monkeypatch.context() as patched:
        patched.setattr(db.session, 'commit', fail)
        host.emit('restart_game')

    names = [message['name'] for message in host.get_received()]
    assert 'error' in names
    assert 'game_reset_complete' in names  # The dashboard waits for this to enable its buttons again
    assert Answers.query.count() == 2


@pytest.mark.parametrize('theme,mode,expected', [
    ('food', 'classic', ('food', 'classic')),
    ('classic', 'new', ('classic', 'simplified')),
    ('aqmjoe', 'classic', ('aqmjoe', 'aqmjoe')),
    ('food', 'aqmjoe', ('aqmjoe', 'aqmjoe')),
])
def test_theme_and_mode_reach_every_page(host, pair, theme, mode, expected):
    state.game_theme, state.game_mode = 'classic', 'classic'
    pair[0].get_received()

    host.emit('set_theme_and_mode', {'theme': theme, 'mode': mode})

    assert (state.game_theme, state.game_mode) == expected
    assert pair[0].received('game_state_sync') == [{'theme': expected[0], 'mode': expected[1]}]


@pytest.mark.parametrize('theme,expected_mode', [('food', 'simplified'), ('classic', 'simplified'), ('aqmjoe', 'aqmjoe')])
def test_changing_only_the_theme_keeps_the_mode_playable(host, pair, theme, expected_mode):
    pair[0].get_received()

    host.emit('change_game_theme', {'theme': theme})

    assert (state.game_theme, state.game_mode) == (theme, expected_mode)
    assert pair[0].received('game_state_sync') == [{'theme': theme, 'mode': expected_mode}]


@pytest.mark.parametrize('event', [
    ('change_game_theme', None),
    ('change_game_theme', {'theme': 7}),
    ('change_game_theme', {'theme': 'space'}),
    ('set_theme_and_mode', {'theme': 'food'}),
    ('set_theme_and_mode', {'theme': 'food', 'mode': 'hard'}),
    ('change_game_look', {'look': 'missing'}),
], ids=str)
def test_unknown_settings_are_refused(host, event):
    before = settings()
    host.get_received()

    host.emit(*event)

    assert len(host.received('error')) == 1
    assert settings() == before


def test_only_dashboards_that_show_teams_are_sent_them(connect, host, pair):
    showing = connect('dashboard_join')
    showing.emit('set_teams_streaming', {'enabled': True})
    host.get_received()
    showing.get_received()

    host.emit('start_game')
    play(pair, 1)

    sent, metrics_only = (client.received('team_status_changed_for_dashboard')[-1] for client in (showing, host))
    assert [team['team_name'] for team in sent['teams']] == ['Pair']
    assert metrics_only['teams'] == []
    for update in (sent, metrics_only):
        assert (update['active_teams_count'], update['ready_players_count']) == (1, 2)

    showing.emit('set_teams_streaming', {'enabled': False})
    showing.get_received()
    play(pair, 1)
    assert showing.received('team_status_changed_for_dashboard')[-1]['teams'] == []


@pytest.mark.parametrize('emit_update,flag,event', [
    (dashboard.emit_dashboard_team_update, '_team_update_computation_in_progress', 'team_status_changed_for_dashboard'),
    (dashboard.emit_dashboard_full_update, '_full_update_computation_in_progress', 'dashboard_update'),
])
def test_counts_are_right_while_another_update_is_computed(host, pair, monkeypatch, emit_update, flag, event):
    dashboard.force_clear_all_caches()
    host.get_received()
    monkeypatch.setattr(dashboard, flag, True)

    emit_update()

    update = host.received(event)[-1]
    assert (update['active_teams_count'], update['ready_players_count']) == (1, 2)


def test_keep_alive_is_acknowledged_only_for_dashboards(host, pair):
    for client in (host, pair[0]):
        client.get_received()
        client.emit('keep_alive')

    assert host.received('keep_alive_ack') == [None]
    assert pair[0].received('keep_alive_ack') == []


def test_downloads_contain_every_answer(host, pair):
    host.emit('start_game')
    play(pair, 2, answers=(True, False))
    expected = [('Pair', answer.question_round_id, answer.assigned_item.value, answer.response_value)
                for answer in Answers.query.order_by(Answers.answer_id)]
    assert [response for *_, response in expected] == [True, False, True, False]

    client = app.test_client()
    listed = client.get('/api/dashboard/data').get_json()['answers']
    assert [(row['team_name'], row['question_round_id'], row['assigned_item'], row['response_value'])
            for row in listed] == expected

    rows = list(csv.DictReader(io.StringIO(client.get('/download').get_data(as_text=True))))
    assert [(row['Team Name'], int(row['Round ID']), row['Question Item (A/B/X/Y)'], row['Answer (True/False)'] == 'True')
            for row in rows] == expected


def test_downloads_work_after_a_team_is_deleted(host, pair):
    host.emit('start_game')
    play(pair, 1)
    db.session.execute(db.delete(Teams))
    db.session.commit()

    client = app.test_client()
    assert {row['team_name'] for row in client.get('/api/dashboard/data').get_json()['answers']} == {'Unknown Team'}
    assert 'Unknown Team' in client.get('/download').get_data(as_text=True)
