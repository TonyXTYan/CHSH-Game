"""Real Socket.IO clients talking to the real event handlers and database."""
import pytest
from flask_socketio import SocketIOTestClient

import src.sockets.dashboard as dashboard
import src.sockets.game  # noqa: F401  (these imports register the socket handlers)
import src.sockets.team_management  # noqa: F401
from src.config import app, socketio
from src.models.quiz_models import Answers, PairQuestionRounds, Teams, db
from src.state import state


class GameClient(SocketIOTestClient):
    """A browser tab: a player's phone or a host dashboard."""

    question = None

    def received(self, name):
        """The first argument of each event called ``name``. This empties the client's queue."""
        messages = self.get_received()
        for message in messages:
            if message['name'] == 'new_question':
                self.question = message['args'][0]
        return [message['args'][0] if message['args'] else None
                for message in messages if message['name'] == name]

    def answer(self, value):
        """Answer the latest question and return any errors the server sent back."""
        self.received('new_question')
        self.emit('submit_answer', {
            'round_id': self.question['round_id'], 'item': self.question['item'], 'answer': value})
        return self.received('error')


def _clear_game():
    db.session.rollback()
    Answers.query.delete()
    PairQuestionRounds.query.delete()
    Teams.query.delete()
    db.session.commit()
    state.reset()
    dashboard.force_clear_all_caches()


@pytest.fixture
def clean_game():
    with app.app_context():
        _clear_game()
        yield
        _clear_game()


@pytest.fixture
def connect(clean_game):
    """Open a client, optionally sending a first event."""
    clients = []

    def _connect(*first_event):
        client = GameClient(app, socketio)
        clients.append(client)
        if first_event:
            client.emit(*first_event)
        return client

    yield _connect
    for client in clients:
        if client.is_connected():
            client.disconnect()


@pytest.fixture
def host(connect):
    return connect('dashboard_join')


@pytest.fixture
def pair(connect):
    """Two players in the team 'Pair'. The game has not started."""
    return [connect('create_team', {'team_name': 'Pair'}), connect('join_team', {'team_name': 'Pair'})]
