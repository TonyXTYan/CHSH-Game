import pytest
from flask_socketio import SocketIOTestClient
from src.config import app, socketio
import src.sockets.dashboard  # noqa: F401  (registers the handlers)
from src.state import state


def _join_reply(client):
    client.get_received()
    client.emit('dashboard_join')
    updates = [message['args'][0] for message in client.get_received() if message['name'] == 'dashboard_update']
    assert len(updates) == 1
    return updates[0]


@pytest.mark.parametrize('paused', [True, False])
def test_join_reply_tells_whether_the_game_is_paused(monkeypatch, paused):
    monkeypatch.setattr(state, 'game_started', True)
    monkeypatch.setattr(state, 'game_paused', paused)
    client = SocketIOTestClient(app, socketio)
    try:
        assert _join_reply(client)['game_state']['paused'] is paused
        # Returning to the tab joins again on the same connection, and no other update follows
        assert _join_reply(client)['game_state']['paused'] is paused
    finally:
        client.disconnect()
