"""The host turns on the highlight of teams that both answered Green and never missed."""
from playwright.sync_api import expect

from test_final_screens import end_game
from test_pages import start_game

ENOUGH_ROUNDS = 32


def play_like_a_quantum_team(pair):
    """Green for two colors, and Red and Carrots for the rest."""
    for number in range(1, ENOUGH_ROUNDS + 1):
        for phone in pair:
            expect(phone.locator('#questionRound')).to_have_text(f'Round {number}')
        two_colors = all('Green' in phone.locator('#trueBtn').inner_text() for phone in pair)
        for phone in pair:
            phone.locator('#trueBtn' if two_colors else '#falseBtn').click()
    for phone in pair:
        expect(phone.locator('#questionRound')).to_have_text(f'Round {ENOUGH_ROUNDS + 1}')


def test_the_highlight_shows_only_when_the_host_turns_it_on(host, pair, open_page):
    viewer = open_page('/dashboard/view')
    start_game(host, pair)
    play_like_a_quantum_team(pair)
    for page in (host, viewer):
        expect(page.locator('.team-row.quantum')).to_have_count(1)
        expect(page.locator('#teams-panel .quantum-badge')).to_be_hidden()
        expect(page.locator('#teams-panel .quantum-note')).to_be_hidden()

    toggle = host.get_by_label('Highlight teams that both said Green and never missed')
    toggle.check()

    late = open_page('/dashboard/view')
    for page in (host, viewer, late):
        badge = page.locator('#teams-panel .quantum-badge')
        expect(badge).to_be_visible()
        expect(badge).to_contain_text('× 8, no misses')
        expect(badge).to_contain_text('By luck: at most 1 in 256')
        expect(page.locator('#teams-panel .quantum-note')).to_be_visible()

    end_game(host)
    for page in (host, viewer, late):
        expect(page.locator('#podium .quantum-badge')).to_be_visible()
    toggle.uncheck()
    for page in (host, viewer, late):
        expect(page.locator('#podium .quantum-badge')).to_be_hidden()
        expect(page.locator('#leaderboard .quantum-note')).to_be_hidden()


def test_the_setting_is_only_for_aqm_joe(host):
    setting = host.locator('#quantum-control')
    expect(setting).to_be_visible()
    host.locator('#theme-dropdown').select_option('food')
    expect(setting).to_be_hidden()
    host.locator('#theme-dropdown').select_option('aqmjoe')
    expect(setting).to_be_visible()
