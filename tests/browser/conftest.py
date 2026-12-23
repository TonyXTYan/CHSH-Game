"""Real pages in Chromium, playing against a real server of their own."""
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import requests
import socketio
from playwright.sync_api import Page, expect

ROOT = Path(__file__).resolve().parents[2]
SOCKET_IO_URL = 'https://cdn.socket.io/4.6.0/socket.io.min.js'
FULL_GAME = 32  # Rounds that ask every pair of questions twice in AQM Joe and classic mode


def pytest_collection_modifyitems(items):
    """Run the browser tests last. Playwright keeps an event loop running, which breaks asyncio.run() in later tests."""
    items.sort(key=lambda item: Path(__file__).parent in item.path.parents)


@pytest.fixture(scope='session')
def browser_type_launch_args(browser_type_launch_args, browser_type):
    """Use the browser at CHROMIUM_PATH if it is set. Without a browser, skip these tests, except in CI."""
    path = os.environ.get('CHROMIUM_PATH')
    if not os.path.exists(path or browser_type.executable_path) and not os.environ.get('CI'):
        pytest.skip('Chromium is missing. Install it with: playwright install chromium')
    return {**browser_type_launch_args, **({'executable_path': path} if path else {})}


@pytest.fixture(scope='session')
def socket_io_script():
    """The script that the pages load from a CDN, fetched once instead of by every page."""
    response = requests.get(SOCKET_IO_URL, timeout=30)
    response.raise_for_status()
    return response.text


class Server:
    """A server with a database of its own, which can be stopped and started again at the same address."""

    def __init__(self, folder):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            self.port = probe.getsockname()[1]
        self.url = f'http://127.0.0.1:{self.port}'
        self._log_path = folder / 'server.log'
        self._env = {key: value for key, value in os.environ.items() if key not in ('TESTING', 'GAME_LOOK', 'JOIN_URL')}
        self._env['DATABASE_URL'] = f"sqlite:///{folder / 'game.db'}"
        self._process = None

    def start(self):
        with open(self._log_path, 'a') as log:
            self._process = subprocess.Popen(
                [sys.executable, '-m', 'gunicorn', 'wsgi:app', '--worker-class', 'eventlet',
                 '--bind', f'127.0.0.1:{self.port}'],
                cwd=ROOT, env=self._env, stdout=log, stderr=log, start_new_session=True)
        for _ in range(100):
            try:
                if requests.get(f'{self.url}/api/server/id', timeout=5).ok:
                    return
            except requests.ConnectionError:
                time.sleep(0.2)
        pytest.fail(f'The server did not start:\n{self._log_path.read_text()}')

    def stop(self, how=signal.SIGTERM):
        if how == signal.SIGTERM:
            self._process.terminate()
        else:
            os.killpg(self._process.pid, how)
        self._process.wait(timeout=20)


@pytest.fixture
def running_server(tmp_path):
    server = Server(tmp_path)
    try:
        server.start()
        yield server
    finally:
        server.stop(signal.SIGKILL)


@pytest.fixture
def server(running_server):
    """The address of a new server with an empty database."""
    return running_server.url


@pytest.fixture
def open_page(new_context, server, socket_io_script):
    """Open a page as a separate device. The test fails if a script on any page throws an error."""
    script_errors = []

    def route(route):
        if route.request.url.startswith(server):
            route.continue_()
        elif route.request.url == SOCKET_IO_URL:
            route.fulfill(content_type='text/javascript', body=socket_io_script)
        else:
            route.abort()  # Analytics

    def _open(path, connected='Connected to server') -> Page:
        page = new_context().new_page()
        page.on('pageerror', lambda error: script_errors.append(f'{path}: {error}'))
        page.route('**/*', route)
        page.goto(server + path)
        status = '#connection-status-dash' if path.startswith('/dashboard') else '#connectionStatus'
        expect(page.locator(status)).to_contain_text(connected)
        return page

    yield _open
    assert script_errors == []


@pytest.fixture
def host(open_page):
    page = open_page('/dashboard')
    page.locator('#advanced-controls-header').click()
    return page


@pytest.fixture
def create():
    def _create(phone, team):
        phone.get_by_role('button', name='Start a team').click()
        phone.get_by_label('Team name', exact=True).fill(team)
        phone.get_by_role('button', name='Start team').click()

    return _create


@pytest.fixture
def join():
    def _join(phone, team='Pair'):
        phone.get_by_role('button', name='Join a team', exact=True).click()
        phone.get_by_role('button', name=f'Join team: {team}').click()

    return _join


@pytest.fixture
def pair(host, open_page, create, join):
    """Two phones in the team 'Pair', joined by tapping through the page. The game has not started."""
    first, second = open_page('/'), open_page('/')
    create(first, 'Pair')
    expect(first.locator('#nextStepTitle')).to_have_text('Get your partner to join')
    join(second)
    for phone in (first, second):
        expect(phone.locator('#nextStepTitle')).to_have_text('Agree your plan')
    return [first, second]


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
