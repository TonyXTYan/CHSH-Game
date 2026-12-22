"""Play the game through the real pages, as players and hosts do."""
import re

import pytest
from playwright.sync_api import expect

START = '#start-game-btn'
PAUSE = '#pause-game-btn'


def create(phone, team):
    phone.get_by_role('button', name='Start a team').click()
    phone.get_by_label('Team name', exact=True).fill(team)
    phone.get_by_role('button', name='Start team').click()


def join(phone, team='Pair'):
    phone.get_by_role('button', name='Join a team', exact=True).click()
    phone.get_by_role('button', name=f'Join team: {team}').click()


@pytest.fixture
def pair(host, open_page):
    """Two phones in the team 'Pair', joined by tapping through the page. The game has not started."""
    first, second = open_page('/'), open_page('/')
    create(first, 'Pair')
    expect(first.locator('#nextStepTitle')).to_have_text('Get your partner to join')
    join(second)
    for phone in (first, second):
        expect(phone.locator('#nextStepTitle')).to_have_text('Agree your plan')
    return [first, second]


def expect_step(phones, title):
    for phone in phones:
        expect(phone.locator('#nextStepTitle')).to_have_text(title)


def start_game(host, pair):
    host.locator(START).click()
    expect_step(pair, 'Tap a card. No talking!')


def reset_game(host):
    button = host.locator('#reset-game-btn')
    button.click()
    expect(button).to_contain_text('Reset game stats?')
    button.click()
    expect(host.locator(START)).to_be_visible()


def play_round(pair, number):
    """Both players tap the second card. In AQM Joe that is Red or Carrots, which always scores."""
    for phone in pair:
        expect(phone.locator('#questionRound')).to_have_text(f'Round {number}')
    for phone in pair:
        phone.locator('#falseBtn').click()
    for phone in pair:
        expect(phone.locator('#questionRound')).to_have_text(f'Round {number + 1}')


def test_players_see_the_result_of_each_round(host, pair):
    start_game(host, pair)

    pair[0].locator('#falseBtn').click()
    expect(pair[0].locator('#nextStepTitle')).to_have_text('Locked in')
    expect(pair[0].locator('#trueBtn')).to_be_disabled()
    pair[1].locator('#falseBtn').click()

    for phone in pair:
        expect(phone.locator('#lastRound')).to_contain_text('Scored!')
        expect(phone.locator('#questionRound')).to_have_text('Round 2')
        expect(phone.locator('#trueBtn')).to_be_enabled()
    expect(host.locator('#total-responses-count')).to_have_text('2')
    expect(host.locator('#ready-players-count')).to_have_text('2')


def test_a_player_who_reloads_can_rejoin_and_play_on(host, pair):
    start_game(host, pair)
    play_round(pair, 1)

    pair[1].reload()
    expect(pair[0].locator('#nextStepTitle')).to_have_text('Get your partner to join')
    expect(pair[0].locator('#questionSection')).to_be_hidden()
    join(pair[1])

    expect_step(pair, 'Tap a card. No talking!')
    play_round(pair, 3)
    expect(host.locator('#total-responses-count')).to_have_text('4')


def test_pause_stops_the_cards_until_the_host_resumes(host, pair):
    start_game(host, pair)

    host.locator(PAUSE).click()
    expect_step(pair, 'Paused')
    expect(host.locator(PAUSE)).to_have_text('Resume')
    for phone in pair:
        expect(phone.locator('#trueBtn')).to_be_disabled()
        expect(phone.locator('#falseBtn')).to_be_disabled()

    host.locator(PAUSE).click()
    expect_step(pair, 'Tap a card. No talking!')
    play_round(pair, 1)


def test_reset_takes_everyone_back_to_the_start(host, pair):
    start_game(host, pair)
    play_round(pair, 1)

    reset_game(host)

    expect_step(pair, 'Agree your plan')
    expect(host.locator(START)).to_be_visible()
    expect(host.locator(PAUSE)).to_be_hidden()
    expect(host.locator('#total-responses-count')).to_have_text('0')

    start_game(host, pair)
    play_round(pair, 1)


def test_a_paused_game_can_be_reset_and_started_again(host, pair):
    start_game(host, pair)
    host.locator(PAUSE).click()
    expect_step(pair, 'Paused')

    reset_game(host)
    start_game(host, pair)

    expect(host.locator(PAUSE)).to_have_text('Pause')
    play_round(pair, 1)


def test_players_who_join_during_a_pause_wait_for_the_host(host, pair, open_page):
    start_game(host, pair)
    host.locator(PAUSE).click()
    expect_step(pair, 'Paused')

    # One returns to a team that saw the pause, and two make a team that did not
    pair[1].reload()
    join(pair[1])
    late = [open_page('/'), open_page('/')]
    create(late[0], 'Late')
    join(late[1], 'Late')

    everyone = pair + late
    expect_step(everyone, 'Paused')
    for phone in everyone:
        expect(phone.locator('#trueBtn')).to_be_disabled()

    host.locator(PAUSE).click()
    expect_step(everyone, 'Tap a card. No talking!')
    play_round(late, 1)
    play_round(pair, 2)


@pytest.mark.parametrize('paused', [False, True])
def test_dashboard_reload_keeps_the_game_controls(host, pair, paused):
    host.locator('#theme-dropdown').select_option('food')
    expect(host.locator('#current-game-theme')).to_have_text('Food')
    expect(host.locator('#current-game-mode')).to_have_text('Simplified')
    start_game(host, pair)
    if paused:
        host.locator(PAUSE).click()
        expect(host.locator(PAUSE)).to_have_text('Resume')

    # A second visit must not depend on what this browser remembers
    host.evaluate('localStorage.clear()')
    host.reload()

    expect(host.locator(START)).to_be_hidden()
    expect(host.locator(PAUSE)).to_have_text('Resume' if paused else 'Pause')
    expect(host.locator('#game-control-text')).to_have_text('Game paused' if paused else 'No talking')
    expect(host.locator('#current-game-mode')).to_have_text('Simplified')
    expect(host.locator('#theme-dropdown')).to_have_value('food')


def test_view_only_dashboard_follows_the_game_without_controls(host, pair, open_page):
    viewer = open_page('/dashboard/view')
    expect(viewer.locator('.host-only')).not_to_have_count(0)
    expect(viewer.locator('.host-only:visible')).to_have_count(0)

    start_game(host, pair)
    play_round(pair, 1)

    expect(viewer.locator('#game-control-text')).to_have_text('No talking')
    expect(viewer.locator('#total-responses-count')).to_have_text('2')
    expect(viewer.locator('.host-only:visible')).to_have_count(0)


def test_the_look_changes_on_every_page_and_survives_a_reload(host, pair, open_page):
    second_host = open_page('/dashboard')
    pages = [host, second_host, *pair, open_page('/dashboard/view')]
    background = 'getComputedStyle(document.body).backgroundColor'

    colors = set()
    for look in ('clean-dark', 'clean-light', 'green-table'):
        host.locator('#look-dropdown').select_option(look)
        for page in pages:
            expect(page.locator('html')).to_have_attribute('data-look', look)
        expect(second_host.locator('#look-dropdown')).to_have_value(look)
        colors.add(pair[0].evaluate(background))
    assert len(colors) == 3

    host.evaluate('localStorage.clear()')
    host.reload()
    expect(host.locator('html')).to_have_attribute('data-look', 'green-table')
    expect(host.locator('#look-dropdown')).to_have_value('green-table')
    # The questions are a separate setting
    expect(host.locator('#theme-dropdown')).to_have_value('aqmjoe')


@pytest.mark.parametrize('theme,answers', [
    ('food', ['Choose', 'Skip']),
    ('classic', ['True', 'False']),
])
def test_the_theme_changes_the_cards_during_a_game(host, pair, theme, answers):
    start_game(host, pair)
    expect(pair[0].locator('#trueBtn .card-name')).to_have_text(re.compile('Green|Peas'))

    host.locator('#theme-dropdown').select_option(theme)

    for phone in pair:
        expect(phone.locator('#trueBtn .card-name')).to_have_text(answers[0])
        expect(phone.locator('#falseBtn .card-name')).to_have_text(answers[1])
        expect(phone.locator('.other-card:visible')).to_have_count(0)


def test_the_teams_table_shows_scores_and_details(host, pair):
    start_game(host, pair)
    play_round(pair, 1)

    row = host.locator('#active-teams-table tbody tr')
    expect(row).to_have_count(1)
    expect(row).to_contain_text('Pair')
    expect(row).to_contain_text('100.0%')
    row.get_by_role('button', name='View').click()
    expect(host.locator('#modal-team-name')).to_have_text('Pair')
    expect(host.locator('#modal-new-success-rate')).to_contain_text('100')
    host.locator('.close-modal').click()
    expect(host.locator('#team-details-modal')).to_be_hidden()

    pair[1].reload()
    expect(row).to_contain_text('Needs a partner')


@pytest.mark.parametrize('name,message', [
    ('', 'Please enter a team name'),
    ('a/b', 'may only contain letters'),
    ('Pair', 'already exists'),
])
def test_an_unusable_team_name_is_explained(pair, open_page, name, message):
    phone = open_page('/')
    create(phone, name)

    expect(phone.locator('#statusMessage')).to_contain_text(message)
    expect(phone.locator('#createTeamSection')).to_be_visible()
