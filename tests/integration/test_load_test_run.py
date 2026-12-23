"""Run the load test script against a real gunicorn/eventlet server."""
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def server(tmp_path):
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, DATABASE_URL=f'sqlite:///{tmp_path / "game.db"}')
    env.pop('TESTING', None)  # Run with eventlet, as in production
    log_path = tmp_path / 'server.log'
    with open(log_path, 'w') as log:
        process = subprocess.Popen(
            [sys.executable, '-m', 'gunicorn', 'wsgi:app', '--worker-class', 'eventlet', '--bind', f'127.0.0.1:{port}'],
            cwd=ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
    try:
        deadline = time.time() + 30
        while True:
            try:
                requests.get(url, timeout=2)
                break
            except requests.exceptions.RequestException:
                assert time.time() < deadline, log_path.read_text()
                time.sleep(0.1)
        yield url
    finally:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


@pytest.mark.integration
def test_the_simulated_host_starts_a_game_that_teams_play(server, tmp_path):
    config = tmp_path / 'config.yaml'
    # Everything else keeps its default. The simulated host is on by default.
    config.write_text(f'deployment_url: {server}\nnum_teams: 2\nmin_response_delay: 0.1\nmax_response_delay: 1.0\n'
                      'max_rounds_per_team: 5\nsave_results: false\n')

    run = subprocess.run(
        [sys.executable, str(ROOT / 'chsh_load_test.py'), '--config', str(config)],
        cwd=tmp_path, env=dict(os.environ, PYTHONIOENCODING='utf-8'), capture_output=True, text=True, timeout=60)

    output = run.stdout + run.stderr
    assert 'All 2 teams are ready!' in output, output
    assert '4 players ready for game' in output, output
    assert 'Load test completed successfully' in output, output
    assert re.search(r'Game Started +✓', output), output
    answers = re.search(r'Answers Submitted +(\d+)', output)
    assert answers and int(answers[1]) >= 10, output  # Two players, five rounds
    assert re.search(r'Total Errors +0 ', output), output
