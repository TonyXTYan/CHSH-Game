"""The host picks the look of every page."""
import re
from pathlib import Path

import pytest
from flask_socketio import SocketIOTestClient

import src.sockets.dashboard  # noqa: F401  (these imports register the socket handlers)
import src.sockets.team_management  # noqa: F401
from src.config import app, socketio
from src.looks import GAME_LOOKS, get_default_look
from src.state import state

LOOKS_CSS = Path(__file__).parents[2] / 'src' / 'static' / 'looks.css'


@pytest.fixture(autouse=True)
def clean_state():
    state.reset()
    yield
    state.reset()


@pytest.fixture
def connect():
    clients = []

    def _connect():
        client = SocketIOTestClient(app, socketio)
        clients.append(client)
        return client

    yield _connect
    for client in clients:
        client.disconnect()


def received(client, name):
    return [message['args'][0] for message in client.get_received() if message['name'] == name]


def test_host_changes_the_look_for_everyone(connect):
    host, player = connect(), connect()
    host.emit('dashboard_join')
    assert received(player, 'connection_established')[0]['game_look'] == 'clean'

    host.emit('change_game_look', {'look': 'clean-dark'})

    assert received(host, 'game_look_changed') == [{'look': 'clean-dark'}]
    assert received(player, 'game_look_changed') == [{'look': 'clean-dark'}]
    # A player who joins later gets it too
    assert received(connect(), 'connection_established')[0]['game_look'] == 'clean-dark'


@pytest.mark.parametrize('data', [{'look': 'unknown'}, {'look': ['clean']}, {}, None, 'clean-dark'])
def test_unsupported_look_is_refused(connect, data):
    host = connect()
    host.emit('dashboard_join')
    host.get_received()
    host.emit('change_game_look', data)
    assert received(host, 'error')
    assert state.game_look == 'clean'


def test_player_cannot_change_the_look(connect):
    player = connect()
    player.emit('change_game_look', {'look': 'clean-dark'})
    assert received(player, 'error')
    assert state.game_look == 'clean'


@pytest.mark.parametrize('setting,look', [
    ('', 'clean'), ('clean-dark', 'clean-dark'), ('green-table', 'green-table'), ('typo', 'clean'),
])
def test_server_setting_picks_the_first_look(monkeypatch, setting, look):
    monkeypatch.setenv('GAME_LOOK', setting)
    assert get_default_look() == look


def test_menu_lists_every_look():
    looks = app.test_client().get('/api/looks').get_json()
    assert {look['name']: look['label'] for look in looks} == GAME_LOOKS


def test_every_look_has_colors():
    css = LOOKS_CSS.read_text(encoding='utf-8')
    styled = set(re.findall(r"^\[data-look='([\w-]+)'\]", css, re.M))
    # The plain :root block is clean-light, and looks.js turns "clean" into clean-light or clean-dark
    assert styled == set(GAME_LOOKS) - {'clean', 'clean-light'}
