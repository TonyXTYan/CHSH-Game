"""What players and hosts see and tap beyond a perfect game: missed rounds, ties, late teams and small phones."""
import re
import sqlite3

import pytest
from playwright.sync_api import expect

from test_final_screens import end_game
from test_live_event import team_row
from test_pages import PAUSE, START, expect_step, play_round, start_game


def set_classic_questions(host, mode):
    """The A/B/X/Y questions, in 'Simplified' or 'Classic' mode."""
    host.locator('#toggle-mode-btn').click()
    if mode == 'Classic':
        expect(host.locator('#current-game-mode')).to_have_text('Simplified')
        host.locator('#toggle-mode-btn').click()
    expect(host.locator('#current-game-mode')).to_have_text(mode)


def test_every_page_agrees_on_the_score_of_an_imperfect_team(host, pair):
    set_classic_questions(host, 'Simplified')
    start_game(host, pair)

    # Different answers score only when the questions are B and Y. A full game asks each pair of questions.
    rounds, scored, pairs_seen = 0, 0, set()
    while len(pairs_seen) < 4:
        rounds += 1
        assert rounds <= 20, f'Only these questions were asked: {pairs_seen}'
        for phone in pair:
            expect(phone.locator('#questionRound')).to_have_text(f'Round {rounds}')
        asked = tuple(phone.locator('#questionItem').inner_text() for phone in pair)
        assert asked[0] in 'AB' and asked[1] in 'XY'
        pairs_seen.add(asked)
        scored += asked == ('B', 'Y')

        pair[0].locator('#trueBtn').click()
        pair[1].locator('#falseBtn').click()

        for phone, mine, partners in ((pair[0], f'{asked[0]} True', f'{asked[1]} False'),
                                      (pair[1], f'{asked[1]} False', f'{asked[0]} True')):
            expect(phone.locator('#questionRound')).to_have_text(f'Round {rounds + 1}')
            result = phone.locator('#lastRound')
            expect(result).to_contain_text('Scored!' if asked == ('B', 'Y') else 'Missed')
            expect(result).to_contain_text(re.compile(f'You\\s*{mine}\\s*Partner\\s*{partners}'))

    percent = 100 * scored / rounds
    expect(team_row(host, 'Pair')).to_contain_text(f'{percent:.1f}%')
    end_game(host)
    expect(host.locator('#podium .place-1')).to_contain_text(f'{scored} of {rounds} rounds')
    for phone in pair:
        expect(phone.locator('#nextStepText')).to_have_text(f'{scored} of {rounds} rounds scored')
        expect(phone.locator('#finalKinds')).to_contain_text(re.compile(f'B and Y\\s*{scored} of {scored}'))


def test_the_dashboard_shows_when_a_team_beats_the_classical_limit(open_page, tmp_path):
    # 140 of 164 matching answers is a correlation of 0.707, as entangled players get
    save_team(tmp_path / 'game.db', 'Quantum', matches=140)
    save_team(tmp_path / 'game.db', 'Classical', matches=123)  # A correlation of 0.5, so CHSH = 2
    host = open_page('/dashboard')
    host.locator('#advanced-controls-header').click()
    set_classic_questions(host, 'Classic')
    host.locator('#show-inactive').check()
    host.locator(START).click()  # The scores are hidden until then

    quantum = team_row(host, 'Quantum').locator('td:nth-child(8)')
    classical = team_row(host, 'Classical').locator('td:nth-child(8)')
    expect(quantum).to_be_visible()
    expect(quantum).to_have_text('2.83±0.16')  # 2 / sqrt(164)
    expect(quantum).to_have_css('font-weight', '700')
    expect(classical).to_have_text('2.00±0.16')
    expect(classical).not_to_have_css('font-weight', '700')

    team_row(host, 'Quantum').get_by_role('button', name='View').click()
    expect(host.locator('#modal-classic-chsh')).to_have_text('2.83±0.16')
    expect(host.locator('#modal-new-success-rate')).to_contain_text('85.4%')
    expect(host.locator('#correlation-matrix-table .corr-matrix-data-cell')).to_have_text(
        ['—', '—', '0.707', '0.707', '—', '—', '0.707', '-0.707'] + ['—'] * 8)


def save_team(database, name, matches, repeats=164):
    """Save a finished team that gave matching answers in this many rounds of each pair. For B with Y, they differed."""
    with sqlite3.connect(database, timeout=10) as db:
        team = db.execute('INSERT INTO teams (team_name, is_active) VALUES (?, 0)', (name,)).lastrowid
        number = 0
        for item1, item2 in ('AX', 'AY', 'BX', 'BY'):
            for repeat in range(repeats):
                number += 1
                game_round = db.execute(
                    'INSERT INTO pair_question_rounds (team_id, round_number_for_team, player1_item, player2_item)'
                    ' VALUES (?, ?, ?, ?)', (team, number, item1, item2)).lastrowid
                is_match = (repeat < matches) != (item1 + item2 == 'BY')
                db.executemany(
                    'INSERT INTO answers (team_id, player_session_id, player_slot, question_round_id, assigned_item,'
                    ' response_value) VALUES (?, ?, ?, ?, ?, ?)',
                    [(team, 'one', 1, game_round, item1, True), (team, 'two', 2, game_round, item2, is_match)])
    db.close()


@pytest.mark.parametrize('mode,best,worst', [('AQM Joe', '100%', None), ('Classic', '2.00', '-2.00')])
def test_tied_and_unranked_teams_on_the_final_leaderboard(host, pair, play_full_games, mode, best, worst):
    if mode == 'Classic':
        set_classic_questions(host, mode)
    play_full_games(host, {
        'Twin 1': lambda item: False, 'Twin 2': lambda item: False, 'Beta': lambda item: item in 'AB'})
    play_round(pair, 1)
    end_game(host)

    expect(host.locator('#podium .place-1')).to_contain_text('Joint 1st')
    expect(host.locator('#podium .place-1 .step-names strong')).to_have_text(['Twin 1', 'Twin 2'])
    expect(host.locator('#podium .place-1 .step-score')).to_have_text(best)
    expect(host.locator('#podium .place-2')).to_have_count(0)
    expect(host.locator('#podium .place-3 .step-names')).to_have_text('Beta')
    if worst:
        expect(host.locator('#podium .place-3 .step-score')).to_have_text(worst)
    expect(host.locator('#leaderboard-note')).to_have_text('Pair played too few rounds to be ranked.')

    expect(pair[0].locator('#finalPlace')).to_have_text('Too few rounds to be ranked')
    pair[0].get_by_role('button', name='See the leaderboard').click()
    expect(pair[0].locator('#finalBoard li')).to_have_count(3)
    expect(pair[0].locator('#finalNote')).to_have_text('Pair played too few rounds to be ranked.')


def test_the_list_of_teams_does_not_move_under_a_finger(open_page, create, join):
    creator = open_page('/')
    create(creator, 'First')
    phone = open_page('/')
    phone.get_by_role('button', name='Join a team', exact=True).click()
    rows = phone.locator('#availableTeams button')
    expect(rows).to_have_count(1)

    create(open_page('/'), 'Second')
    show_new = phone.get_by_role('button', name='Show 1 new team')
    expect(show_new).to_be_visible()
    expect(rows).to_have_count(1)
    show_new.click()
    expect(rows).to_have_count(2)
    expect(rows.first).to_contain_text('Second')

    join(open_page('/'), 'First')
    expect(rows.last).to_contain_text('Just filled up')
    expect(rows.last).to_be_disabled()
    rows.first.click()
    expect_step([phone], 'Agree your plan')


def test_a_double_tap_answers_once(host, pair):
    start_game(host, pair)
    pair[0].locator('#falseBtn').dblclick()
    expect_step([pair[0]], 'Locked in')
    pair[1].locator('#falseBtn').click()

    for phone in pair:
        expect(phone.locator('#questionRound')).to_have_text('Round 2')
        expect(phone.locator('#falseBtn')).to_be_enabled()
        expect(phone.locator('#statusMessage')).to_be_hidden()
    expect(host.locator('#total-responses-count')).to_have_text('2')


def test_two_hosts_see_the_same_controls(host, pair, open_page):
    second_host = open_page('/dashboard')
    start_game(host, pair)
    expect(second_host.locator(START)).to_be_hidden()

    second_host.locator(PAUSE).click()
    expect(host.locator(PAUSE)).to_have_text('Resume')
    expect_step(pair, 'Paused')
    host.locator(PAUSE).click()
    expect(second_host.locator(PAUSE)).to_have_text('Pause')

    end_game(second_host)
    expect(host.locator('#leaderboard-title')).to_be_visible()


@pytest.mark.parametrize('look', ['clean-light', 'green-table'])
def test_a_small_phone_shows_the_question_and_both_cards_without_scrolling(host, pair, look):
    host.locator('#look-dropdown').select_option(look)
    phone = pair[0]
    phone.set_viewport_size({'width': 320, 'height': 568})
    start_game(host, pair)
    play_round(pair, 1)  # The result of a round takes up space too

    expect(phone.locator('html')).to_have_attribute('data-look', look)
    for part in ('#nextStepTitle', '#questionItem', '#trueBtn', '#falseBtn'):
        expect(phone.locator(part)).to_be_in_viewport(ratio=1)
    assert phone.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
