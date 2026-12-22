"""A team's rounds keep counting after a player reconnects, which gives them a new session ID."""
from types import SimpleNamespace

import pytest
from flask_socketio import SocketIOTestClient
from sqlalchemy import create_engine, inspect, text

import src.sockets.dashboard as dashboard
import src.sockets.game  # noqa: F401  (these imports register the socket handlers)
import src.sockets.team_management  # noqa: F401
from src.config import app, socketio
from src.models.quiz_models import Answers, PairQuestionRounds, Teams, db
from src.state import state

TEAM = 'Reconnectors'
ROUNDS = 12


def clear_game():
    Answers.query.delete()
    PairQuestionRounds.query.delete()
    Teams.query.delete()
    db.session.commit()
    state.reset()
    dashboard.force_clear_all_caches()


@pytest.fixture(autouse=True)
def clean_game():
    with app.app_context():
        clear_game()
        yield
        clear_game()


class Player:
    def __init__(self):
        self.client = SocketIOTestClient(app, socketio)
        self.question = None

    def read(self):
        for message in self.client.get_received():
            if message['name'] == 'new_question':
                self.question = message['args'][0]

    def join(self, event='join_team'):
        self.client.emit(event, {'team_name': TEAM})
        return self

    def answer(self, value):
        self.read()
        self.client.emit('submit_answer', {
            'round_id': self.question['round_id'], 'item': self.question['item'], 'answer': value})

    def drop(self):
        self.client.disconnect()


@pytest.fixture
def pair():
    host = SocketIOTestClient(app, socketio)
    host.emit('dashboard_join')
    players = [Player().join('create_team'), Player().join()]
    host.emit('start_game')
    yield players
    for client in [host] + [player.client for player in players]:
        if client.is_connected():
            client.disconnect()


def play(pair, rounds=ROUNDS):
    for _ in range(rounds):
        # The players always disagree, so a round's result shows which rules were applied to it
        pair[0].answer(True)
        pair[1].answer(False)


def team_results():
    """The team's stats from the dashboard list and from the by-name functions, which must agree."""
    team = Teams.query.filter_by(team_name=TEAM).one()
    dashboard.force_clear_all_caches()
    listed = next(t for t in dashboard.get_all_teams() if t['team_name'] == TEAM)
    single = dashboard._process_single_team(
        team.team_id, TEAM, team.is_active, None, listed['current_round_number'], None, None)
    for key in ('classic_matrix', 'new_matrix', 'classic_stats', 'new_stats', 'min_stats_sig'):
        assert listed[key] == single[key]
    return listed


def counted_rounds(results):
    totals = [sum(total for row in results[key] for _, total in row)
              for key in ('classic_matrix', 'new_matrix')]
    assert totals[0] == totals[1]
    return totals[0]


def stats(results):
    return {key: results[key] for key in ('classic_matrix', 'new_matrix', 'classic_stats', 'new_stats')}


@pytest.mark.parametrize('dropped', [0, 1])
def test_rounds_count_after_one_player_reconnects(pair, dropped):
    play(pair)
    before = stats(team_results())

    pair[dropped].drop()
    assert stats(team_results()) == before
    pair[dropped] = Player().join()
    assert stats(team_results()) == before

    play(pair)
    assert counted_rounds(team_results()) == 2 * ROUNDS


@pytest.mark.parametrize('event', ['reactivate_team', 'create_team'])
@pytest.mark.parametrize('first_back', [0, 1])
def test_rounds_count_after_both_players_reconnect(pair, event, first_back):
    play(pair)
    before = team_results()

    pair[0].drop()
    pair[1].drop()
    assert stats(team_results()) == stats(before)

    # Whoever returns first becomes player 1, so the players may swap places
    pair[first_back] = Player().join(event)
    combos = state.active_teams[TEAM]['combo_tracker']
    assert sum(combos.values()) == ROUNDS
    pair[1 - first_back] = Player().join()
    assert stats(team_results()) == stats(before)

    play(pair)
    assert counted_rounds(team_results()) == 2 * ROUNDS


@pytest.mark.parametrize('dropped', [0, 1])
def test_round_cut_short_by_a_disconnect_does_not_count(pair, dropped):
    play(pair)
    pair[0].answer(True)
    pair[dropped].drop()
    pair[dropped] = Player().join()

    assert counted_rounds(team_results()) == ROUNDS
    # The completed rounds and the one now being asked, without the one that was cut short
    assert sum(state.active_teams[TEAM]['combo_tracker'].values()) == ROUNDS + 1
    play(pair)
    assert counted_rounds(team_results()) == 2 * ROUNDS


def test_download_matches_dashboard_after_reconnect(pair):
    play(pair)
    pair[0].drop()
    pair[0] = Player().join()
    play(pair)

    rows = app.test_client().get('/download').get_data(as_text=True).splitlines()[1:]
    answers = app.test_client().get('/api/dashboard/data').get_json()['answers']
    assert len(rows) == len(answers) == 2 * counted_rounds(team_results())


def test_answer_times_follow_player_places_after_reconnect(pair):
    """Player 1 returns to place 1 but is listed after player 2, who never left."""
    pair[0].drop()
    pair[0] = Player().join()
    pair[0].answer(True)

    round_id = pair[0].question['round_id']
    current_round = db.session.get(PairQuestionRounds, round_id, populate_existing=True)
    assert current_round.p1_answered_at is not None
    assert current_round.p2_answered_at is None


@pytest.mark.parametrize('slot, sid, expected', [
    (2, 'one', 2),  # The saved slot wins over the current session IDs
    (None, 'one', 1),
    (None, 'two', 2),
    (None, 'gone', None),
])
def test_answer_slot(slot, sid, expected):
    team = SimpleNamespace(player1_session_id='one', player2_session_id='two')
    answer = SimpleNamespace(player_slot=slot, player_session_id=sid)
    assert dashboard._get_answer_slot(answer, team) == expected


def test_startup_adds_player_slot_to_an_older_database(tmp_path):
    from src.main import add_missing_columns

    engine = create_engine(f'sqlite:///{tmp_path / "old.db"}')
    db.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE answers DROP COLUMN player_slot'))

    for _ in range(2):  # The second start finds the column already there
        add_missing_columns(engine)
        columns = [column['name'] for column in inspect(engine).get_columns('answers')]
        assert columns.count('player_slot') == 1
    engine.dispose()
