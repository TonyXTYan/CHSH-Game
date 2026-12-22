"""Which place (player 1 or 2) someone gets when players drop out, leave and come back."""
import pytest

from src.models.quiz_models import PairQuestionRounds, Teams, db
from src.state import state

pytestmark = pytest.mark.integration

JOIN = ('join_team', {'team_name': 'Pair'})


def places():
    db.session.expire_all()
    team = Teams.query.filter_by(team_name='Pair').one()
    return [team.player1_session_id, team.player2_session_id]


def sid_of(player):
    """The server's ID for a player: the one whose place the player was told about."""
    slot = player.received('team_joined')[0]['player_slot']
    return places()[slot - 1], slot


@pytest.mark.parametrize('leaves', [0, 1])
@pytest.mark.parametrize('how', ['leave_team', 'disconnect'])
def test_a_new_partner_takes_the_empty_place_and_its_questions(connect, host, pair, leaves, how):
    host.emit('set_theme_and_mode', {'theme': 'food', 'mode': 'simplified'})
    host.emit('start_game')
    kept_sid = places()[1 - leaves]
    if how == 'disconnect':
        pair[leaves].disconnect()
    else:
        pair[leaves].emit('leave_team', {})
    assert places()[leaves] is None
    status = pair[1 - leaves].received('team_status_update')[-1]
    assert (status['status'], status['disable_input']) == ('waiting_pair', True)

    partner = connect(*JOIN)

    messages = partner.get_received()
    joined = next(m['args'][0] for m in messages if m['name'] == 'team_joined')
    assert joined['player_slot'] == leaves + 1
    assert places()[1 - leaves] == kept_sid
    # Only player 1 is asked A or B in this mode, however late they joined
    question = next(m['args'][0] for m in messages if m['name'] == 'new_question')
    assert question['item'] in ('AB', 'XY')[leaves]
    assert pair[1 - leaves].received('new_question')[-1]['item'] in ('XY', 'AB')[leaves]


@pytest.mark.parametrize('order', [(0, 1), (1, 0)])
def test_questions_follow_the_place_whoever_returns_first(connect, host, pair, order):
    host.emit('set_theme_and_mode', {'theme': 'food', 'mode': 'simplified'})
    host.emit('start_game')
    for index in order:
        pair[index].disconnect()
    assert 'Pair' not in state.active_teams

    first = connect('reactivate_team', {'team_name': 'Pair'})
    second = connect(*JOIN)

    for _ in range(8):
        for player, items in ((first, 'AB'), (second, 'XY')):
            player.received('new_question')
            assert player.question['item'] in items
        assert first.answer(True) == second.answer(True) == []
    assert PairQuestionRounds.query.count() == 10


@pytest.mark.parametrize('stale', [0, 1])
def test_a_place_held_by_a_vanished_player_is_given_away(connect, pair, stale):
    """The database can still name a player whose disconnect was never recorded there."""
    old_sids = places()
    pair[stale].disconnect()
    team = Teams.query.filter_by(team_name='Pair').one()
    setattr(team, f'player{stale + 1}_session_id', old_sids[stale])
    db.session.commit()

    new_sid, slot = sid_of(connect(*JOIN))

    assert slot == stale + 1
    assert new_sid != old_sids[stale]
    assert places()[1 - stale] == old_sids[1 - stale]


def test_dropped_teams_are_offered_for_reconnection(connect, pair):
    pair[1].disconnect()
    visitor = connect('get_reconnectable_teams', {})

    offered = visitor.received('reconnectable_teams')[0]['teams']
    assert [(team['team_name'], team['player_slot']) for team in offered] == [('Pair', 2)]

    connect(*JOIN)
    visitor.emit('get_reconnectable_teams', {})
    assert visitor.received('reconnectable_teams')[0]['teams'] == []


def test_a_third_player_is_refused(connect, pair):
    before = places()

    third = connect(*JOIN)

    assert third.received('error') == [{'message': 'Team is already full.'}]
    assert places() == before
    assert len(state.active_teams['Pair']['players']) == 2
