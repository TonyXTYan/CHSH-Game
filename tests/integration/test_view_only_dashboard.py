"""View-only dashboards get live updates, and the server rejects their control events."""
import pytest
from flask_socketio import SocketIOTestClient

import src.sockets.dashboard  # noqa: F401  (these imports register the socket handlers)
import src.sockets.game  # noqa: F401
import src.sockets.team_management  # noqa: F401
from src.config import app, socketio
from src.models.quiz_models import Answers, PairQuestionRounds, Teams, db
from src.state import state

CONTROL_EVENTS = [
    ('start_game',),
    ('pause_game',),
    ('restart_game',),
    ('toggle_game_mode',),
    ('change_game_theme', {'theme': 'food'}),
    ('set_theme_and_mode', {'theme': 'classic', 'mode': 'classic'}),
    ('change_game_look', {'look': 'clean-dark'}),
    ('set_quantum_highlight', {'enabled': True}),
    ('end_game',),
    ('continue_game',),
]


def clear_game():
    Answers.query.delete()
    PairQuestionRounds.query.delete()
    Teams.query.delete()
    db.session.commit()
    state.reset()


@pytest.fixture(autouse=True)
def clean_game():
    with app.app_context():
        clear_game()
        yield
        clear_game()


@pytest.fixture
def connect():
    clients = []

    def _connect(*join_args):
        client = SocketIOTestClient(app, socketio)
        clients.append(client)
        if join_args:
            client.emit(*join_args)
        return client

    yield _connect
    for client in clients:
        if client.is_connected():
            client.disconnect()


@pytest.fixture
def host(connect):
    return connect('dashboard_join')


@pytest.fixture
def viewer(connect):
    return connect('dashboard_join', {'view_only': True})


def received(client, name):
    """The first argument of each event called ``name``. This empties the client's queue."""
    return [message['args'][0] if message['args'] else None
            for message in client.get_received() if message['name'] == name]


def game_settings():
    return state.game_started, state.game_paused, state.game_mode, state.game_theme, state.game_look, state.game_ended, state.highlight_quantum


def play_one_round(connect, host):
    """Pair two players, start the game and answer the first question."""
    players = [connect(), connect()]
    players[0].emit('create_team', {'team_name': 'Pair'})
    players[1].emit('join_team', {'team_name': 'Pair'})
    host.emit('start_game')
    for player in players:
        question = received(player, 'new_question')[0]
        player.emit('submit_answer', {'round_id': question['round_id'], 'item': question['item'], 'answer': True})
    assert Answers.query.count() == 2


@pytest.mark.integration
@pytest.mark.parametrize('event', CONTROL_EVENTS, ids=lambda event: event[0])
def test_control_events_are_rejected(connect, host, viewer, event):
    play_one_round(connect, host)
    if event[0] == 'continue_game':
        host.emit('end_game')
    before = game_settings()
    host.get_received()
    viewer.get_received()

    viewer.emit(*event)

    assert [message['name'] for message in viewer.get_received()] == ['error']
    assert host.get_received() == []
    assert game_settings() == before
    assert Answers.query.count() == 2


@pytest.mark.integration
@pytest.mark.parametrize('event', CONTROL_EVENTS, ids=lambda event: event[0])
def test_host_can_still_use_control_events(connect, host, viewer, event):
    play_one_round(connect, host)
    if event[0] == 'continue_game':
        host.emit('end_game')
    before = game_settings()
    if event[0] == 'start_game':
        state.game_started = False
    host.get_received()

    host.emit(*event)

    assert received(host, 'error') == []
    if event[0] == 'start_game':
        assert state.game_started
    else:
        assert game_settings() != before


@pytest.mark.integration
def test_viewer_gets_the_same_live_updates_as_the_host(connect, host, viewer):
    for client in (host, viewer):
        client.emit('set_teams_streaming', {'enabled': True})
        client.emit('request_teams_update')
        assert received(client, 'dashboard_update')

    play_one_round(connect, host)
    host.emit('pause_game')

    host_messages = host.get_received()
    viewer_messages = viewer.get_received()
    assert viewer_messages == host_messages
    names = {message['name'] for message in viewer_messages}
    assert {'dashboard_update', 'team_status_changed_for_dashboard',
            'new_answer_for_dashboard', 'game_state_changed'} <= names
    last_update = [m for m in viewer_messages if m['name'] == 'dashboard_update'][-1]['args'][0]
    assert last_update['game_state']['paused'] is True
    assert last_update['teams'][0]['team_name'] == 'Pair'


@pytest.mark.integration
def test_joining_again_does_not_lift_view_only(viewer):
    viewer.emit('dashboard_join')
    assert received(viewer, 'dashboard_update')

    viewer.emit('start_game')

    assert received(viewer, 'error')
    assert not state.game_started


@pytest.mark.integration
@pytest.mark.parametrize('options', [{}, {'view_only': False}, None])
def test_join_without_the_flag_is_a_host(connect, options):
    client = connect('dashboard_join', options)
    client.emit('start_game')
    assert state.game_started


@pytest.mark.integration
def test_disconnect_forgets_the_viewer(viewer):
    assert len(state.view_only_dashboards) == 1
    viewer.disconnect()
    assert state.view_only_dashboards == set()
    assert state.dashboard_clients == set()
