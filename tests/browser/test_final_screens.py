"""The end of the game on every page."""
import pytest
from playwright.sync_api import expect

from test_pages import expect_step, play_round, start_game

END = '#end-game-btn'


def end_game(host):
    host.locator(END).click()
    expect(host.locator(END)).to_have_text('Tap again to end')
    host.locator(END).click()
    expect(host.locator('#leaderboard-title')).to_be_visible()


def test_one_tap_does_not_end_the_game(host, pair):
    expect(host.locator(END)).to_be_hidden()
    start_game(host, pair)
    host.locator(END).dblclick()
    expect(host.locator(END)).to_have_text('Tap again to end')
    expect(host.locator(END)).to_have_text('End game and show scores', timeout=6000)
    play_round(pair, 1)


def test_everyone_sees_the_final_scores(host, pair, open_page):
    viewer = open_page('/dashboard/view')
    start_game(host, pair)
    play_round(pair, 1)
    end_game(host)

    late = open_page('/dashboard/view')
    for dashboard in (host, viewer, late):
        expect(dashboard.locator('#podium .place-1')).to_contain_text('Pair')
        expect(dashboard.locator('#podium .place-1')).to_contain_text('100%')
        expect(dashboard.locator('#game-control-text')).to_be_hidden()
    expect(viewer.locator('.host-only:visible')).to_have_count(0)

    expect_step(pair, '100%')
    phone = pair[0]
    expect(phone.locator('#gameHeader')).to_have_text('Final score for Pair')
    expect(phone.locator('#nextStepText')).to_have_text('1 of 1 rounds scored')
    expect(phone.locator('#finalPlace')).to_have_text('1st of 1 team')
    expect(phone.locator('#questionSection')).to_be_hidden()
    phone.get_by_role('button', name='See the leaderboard').click()
    expect_step([phone], 'Leaderboard')
    expect(phone.locator('#finalBoard .mine')).to_contain_text('Pair')
    phone.get_by_role('button', name='Back to my score').click()
    expect_step([phone], '100%')

    # Phones often lose the connection while people look at the big screen
    phone.reload()
    expect_step([phone], '100%')
    # Someone new can still join
    expect_step([open_page('/')], 'Two players, one plan')


@pytest.mark.parametrize('paused', [False, True])
def test_the_host_can_carry_on(host, pair, paused):
    start_game(host, pair)
    play_round(pair, 1)
    pair[0].locator('#falseBtn').click()
    expect_step([pair[0]], 'Locked in')
    if paused:
        host.locator('#pause-game-btn').click()
    end_game(host)

    host.get_by_role('button', name='Carry on playing').click()

    if paused:
        expect_step(pair, 'Paused')
        host.locator('#pause-game-btn').click()
    expect(host.locator('#game-control-text')).to_have_text('No talking')
    expect(pair[1].locator('#questionRound')).to_have_text('Round 2')
    pair[1].locator('#falseBtn').click()
    for phone in pair:
        expect(phone.locator('#questionRound')).to_have_text('Round 3')
    play_round(pair, 3)


def test_new_game_asks_first_and_starts_afresh(host, pair):
    start_game(host, pair)
    play_round(pair, 1)
    end_game(host)

    button = host.locator('#new-game-btn')
    button.click()
    expect(button).to_have_text('Tap again to clear scores')
    expect_step(pair, '100%')
    button.click()

    expect_step(pair, 'Agree your plan')
    expect(host.locator('#leaderboard')).to_be_hidden()
    expect(host.locator('#game-control-text')).to_have_text('Find a partner and join')
    start_game(host, pair)
    play_round(pair, 1)
