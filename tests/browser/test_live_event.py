"""What a host and a room full of players rely on during an event."""
import csv
import re
import threading

import pytest
import socketio
from playwright.sync_api import expect

FULL_GAME = 32  # Rounds that ask every pair of questions twice in AQM Joe and classic mode


@pytest.fixture
def play_full_games(server):
    """Play a full game with simulated teams: {team name: strategy}, where a strategy maps a question to an answer."""
    clients = []

    def connect():
        client = socketio.Client()
        clients.append(client)
        return client

    def add_player(event, team, strategy, joined, finished):
        client = connect()

        @client.on('new_question')
        def answer(question):
            if question['round_number'] > FULL_GAME:
                finished.set()
            else:
                client.emit('submit_answer', {
                    'round_id': question['round_id'], 'item': question['item'], 'answer': strategy(question['item'])})

        client.on('team_created', lambda data: joined.set())
        client.on('team_joined', lambda data: joined.set())
        client.connect(server)
        client.emit(event, {'team_name': team})
        assert joined.wait(10), f'{team} did not form'

    def _play(host, strategies):
        games = []
        for team, strategy in strategies.items():
            for event in ('create_team', 'join_team'):
                games.append(threading.Event())
                add_player(event, team, strategy, threading.Event(), games[-1])
        host.locator('#start-game-btn').click()
        for finished in games:
            assert finished.wait(30), 'The simulated game did not finish'

    yield _play
    for client in clients:
        client.disconnect()


def team_row(host, team):
    return host.locator('#active-teams-table tbody tr').filter(has_text=team)


def team_names(host):
    return host.locator('#active-teams-table tbody tr td:first-child')


def test_the_best_team_gets_the_trophy_in_every_mode(host, play_full_games):
    # Matching answers score 100% in AQM Joe and reach the classical limit, CHSH = 2.
    # The other team answers questions of different kinds differently, which gives CHSH = -2.
    play_full_games(host, {'Beta': lambda item: item in 'AB', 'Winner': lambda item: False})

    expect(team_row(host, 'Winner')).to_contain_text('Yes 🏆')
    expect(team_row(host, 'Winner')).to_contain_text('100.0%')
    expect(team_row(host, 'Beta')).to_contain_text('Yes')
    expect(team_row(host, 'Beta')).not_to_contain_text('🏆')
    host.locator('#sort-teams').select_option('name')
    expect(team_names(host)).to_have_text(['Beta', 'Winner'])
    host.locator('#sort-teams').select_option('success-rate')
    expect(team_names(host)).to_have_text(['Winner', 'Beta'])

    for mode in ('Simplified', 'Classic'):
        host.locator('#toggle-mode-btn').click()
        expect(host.locator('#current-game-mode')).to_have_text(mode)

    expect(host.locator('#header-stat4')).to_be_visible()
    expect(team_row(host, 'Winner').locator('td:nth-child(8)')).to_have_text(re.compile(r'^\s*2\.00'))
    expect(team_row(host, 'Beta').locator('td:nth-child(8)')).to_have_text(re.compile(r'^\s*-2\.00'))
    expect(team_row(host, 'Winner')).to_contain_text('🏆')
    expect(team_row(host, 'Beta')).not_to_contain_text('🏆')
    expect(team_names(host)).to_have_text(['Winner', 'Beta'])


def test_a_team_without_enough_rounds_gets_no_trophy(host, pair):
    host.locator('#start-game-btn').click()
    for phone in pair:
        phone.locator('#falseBtn').click()

    expect(team_row(host, 'Pair')).to_contain_text('100.0%')
    expect(team_row(host, 'Pair')).to_contain_text('Not yet')
    expect(team_row(host, 'Pair')).not_to_contain_text('🏆')


@pytest.mark.parametrize('warning', [True, False], ids=['shutdown', 'crash'])
def test_everyone_recovers_when_the_server_restarts(host, pair, running_server, warning):
    host.locator('#start-game-btn').click()
    for phone in pair:
        expect(phone.locator('#nextStepTitle')).to_have_text('Tap a card. No talking!')

    if warning:
        running_server.stop()
    else:
        running_server.stop(9)
    for phone in pair:
        expect(phone.locator('#statusMessage')).to_contain_text('You lost connection')
        expect(phone.locator('#questionSection')).to_be_hidden()
    expect(host.locator('#connection-status-dash')).to_have_text('Disconnected from server')
    running_server.start()

    for page, status in [(host, '#connection-status-dash')] + [(phone, '#connectionStatus') for phone in pair]:
        expect(page.locator(status)).to_contain_text('Connected to server', timeout=15000)
    expect(host.locator('#start-game-btn')).to_be_visible()
    expect(host.locator('#pause-game-btn')).to_be_hidden()

    # The team is still listed, so its players do not need to make a new one
    pair[0].get_by_text('Rejoin an earlier team').click()
    pair[0].get_by_role('button', name='Rejoin team: Pair').click()
    pair[1].get_by_role('button', name='Join team: Pair').click()
    for phone in pair:
        expect(phone.locator('#nextStepTitle')).to_have_text('Agree your plan')
    host.locator('#start-game-btn').click()
    for phone in pair:
        phone.locator('#falseBtn').click()
        expect(phone.locator('#questionRound')).to_have_text(re.compile('Round [12]'))
    expect(host.locator('#total-responses-count')).to_have_text('2')


def test_a_team_that_left_can_return_with_its_score(host, pair):
    host.locator('#start-game-btn').click()
    for phone in pair:
        phone.locator('#falseBtn').click()
    expect(team_row(host, 'Pair')).to_contain_text('100.0%')

    for phone in pair:
        phone.reload()
    expect(team_row(host, 'Pair')).to_have_count(0)
    host.locator('#show-inactive').check()
    expect(team_row(host, 'Pair')).to_contain_text('Inactive')
    host.locator('#show-inactive').uncheck()

    phone = pair[0]
    phone.get_by_role('button', name='Join a team', exact=True).click()
    phone.get_by_text('Rejoin an earlier team').click()
    phone.get_by_role('button', name='Rejoin team: Pair').click()
    expect(phone.locator('#nextStepTitle')).to_have_text('Get your partner to join')
    expect(team_row(host, 'Pair')).to_contain_text('Needs a partner')
    expect(team_row(host, 'Pair')).to_contain_text('100.0%')


def test_the_plan_is_marked_on_the_cards_and_survives_a_reload(host, pair, join):
    phone = pair[1]
    for label in ('Red', 'Carrots'):
        phone.locator('.plan-card', has_text=label).click()
        expect(phone.locator('.plan-card', has_text=label)).to_have_attribute('aria-pressed', 'true')
    host.locator('#start-game-btn').click()
    expect(phone.locator('#falseBtn .card-note')).to_have_text('Your plan')
    expect(phone.locator('#trueBtn .card-note')).to_have_text('')

    phone.reload()
    join(phone)

    expect(phone.locator('#falseBtn .card-note')).to_have_text('Your plan')
    expect(pair[0].locator('#falseBtn .card-note')).to_have_text('')  # Only this phone knows the plan


def test_a_partner_finds_the_team_by_name(host, pair, open_page, create):
    create(open_page('/'), 'Zebra')
    create(open_page('/'), 'Apple')
    phone = open_page('/')
    phone.get_by_role('button', name='Join a team', exact=True).click()
    rows = phone.locator('#availableTeams button')
    expect(rows).to_have_count(2)  # The full team is not offered

    phone.get_by_label('Find by team name').fill('zeb')
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text('Zebra')
    phone.get_by_label('Find by team name').fill('nobody')
    expect(phone.locator('#availableTeams')).to_contain_text('No waiting team matches “nobody”')


def test_the_dashboard_shows_where_to_join(host, server):
    expect(host.locator('#join-link')).to_have_attribute('href', server)
    expect(host.locator('#join-qr-code')).to_be_visible()
    assert host.locator('#join-qr-code').evaluate('image => image.naturalWidth') > 0


def test_answers_can_be_followed_and_downloaded(host, pair):
    host.locator('#toggle-answers-btn').click()
    host.locator('#start-game-btn').click()
    log = host.locator('#answer-log-table tbody tr')
    pair[0].locator('#falseBtn').click()
    expect(log).to_have_count(1)
    # Pausing sends the dashboard an update, which must leave the log on
    host.locator('#pause-game-btn').click()
    expect(host.locator('#pause-game-btn')).to_have_text('Resume')
    host.locator('#pause-game-btn').click()
    expect(host.locator('#pause-game-btn')).to_have_text('Pause')
    pair[1].locator('#falseBtn').click()

    expect(log).to_have_count(2)
    expect(log.first).to_contain_text('Pair')
    expect(log.first).to_contain_text('false')

    with host.expect_download() as download:
        host.get_by_role('button', name='Download CSV (JavaScript)').click()
    with open(download.value.path(), newline='') as file:
        rows = list(csv.DictReader(file))
    assert [(row['Team Name'], row['Answer (True/False)']) for row in rows] == [('Pair', 'false')] * 2
