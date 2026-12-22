"""Stop a real gunicorn/eventlet server while its players are disconnecting."""
import os
import signal
import socket
import subprocess
import sys
import threading
import time

import pytest
import requests
import socketio

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAYERS = 12


def _free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def _in_parallel(actions):
    threads = [threading.Thread(target=action) for action in actions]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)


@pytest.mark.integration
@pytest.mark.parametrize('leaving', [0, PLAYERS // 2, PLAYERS], ids=['none', 'half', 'all'])
def test_server_stops_promptly_while_players_disconnect(tmp_path, leaving):
    port = _free_port()
    url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, DATABASE_URL=f'sqlite:///{tmp_path / "game.db"}')
    env.pop('TESTING', None)  # Run with eventlet, as in production
    log_path = tmp_path / 'server.log'
    clients = []
    notified = []

    with open(log_path, 'w') as log:
        server = subprocess.Popen(
            [sys.executable, '-m', 'gunicorn', 'wsgi:app', '--worker-class', 'eventlet',
             '--bind', f'127.0.0.1:{port}'],
            cwd=REPO_ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
    try:
        deadline = time.time() + 30
        while True:
            try:
                requests.get(url, timeout=2)
                break
            except requests.exceptions.RequestException:
                assert time.time() < deadline, log_path.read_text()
                time.sleep(0.1)

        for i in range(PLAYERS):
            client = socketio.Client(reconnection=False)
            joined = threading.Event()
            client.on('team_created', lambda *_, e=joined: e.set())
            client.on('team_joined', lambda *_, e=joined: e.set())
            client.on('server_shutdown', lambda *_, n=i: notified.append(n))
            client.connect(url, transports=['websocket'])
            clients.append(client)
            client.emit('join_team' if i % 2 else 'create_team', {'team_name': f'Team{i // 2}'})
            assert joined.wait(5), log_path.read_text()

        # Players leave one per team first, so handlers write to the database and notify teammates
        order = clients[::2] + clients[1::2]
        _in_parallel([client.disconnect for client in order[:leaving]])
        server.send_signal(signal.SIGTERM)
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pytest.fail(f'Server still running 5s after SIGTERM\n{log_path.read_text()}')

        output = log_path.read_text()
        assert server.returncode == 0, output
        assert 'database is locked' not in output
        if leaving == 0:
            assert len(notified) == PLAYERS
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGKILL)
            server.wait()
        _in_parallel([client.disconnect for client in clients])
