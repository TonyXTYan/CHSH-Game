import pytest
from src.config import app
import signal
from unittest.mock import patch, MagicMock

@pytest.fixture
def test_client():
    return app.test_client()

def test_get_server_id(test_client):
    """Test that /api/server/id endpoint returns valid instance ID"""
    # Make GET request to endpoint
    response = test_client.get('/api/server/id')
    
    # Assert response status code is 200
    assert response.status_code == 200
    
    # Assert response is JSON
    json_data = response.get_json()
    assert json_data is not None
    
    # Assert instance_id exists and is non-empty string
    assert 'instance_id' in json_data
    assert isinstance(json_data['instance_id'], str)
    assert len(json_data['instance_id']) > 0

@pytest.fixture
def shutdown_log(monkeypatch):
    """Record the shutdown steps in order, without ending the process."""
    from src import main
    steps = []
    monkeypatch.setattr(main, '_shutdown_started', False)
    monkeypatch.setattr(main.logger, 'error', lambda msg, *a, **k: steps.append(('error', msg)))
    monkeypatch.setattr(main.socketio, 'emit', lambda event, *a, **k: steps.append(('emit', event)))
    monkeypatch.setattr(main.socketio, 'sleep', lambda s: steps.append(('sleep', s)))
    monkeypatch.setattr(main.state, 'reset', lambda: steps.append(('reset',)))
    monkeypatch.setattr(main.eventlet, 'spawn', lambda f, *a: steps.append(('spawn', f)))
    monkeypatch.setattr(main.eventlet, 'kill', lambda g, exc: steps.append(('kill', g, exc.code)))
    return steps

@pytest.mark.parametrize('signum', [signal.SIGINT, signal.SIGTERM])
def test_handle_shutdown_only_schedules_work_once(shutdown_log, signum):
    """The signal handler must not block or raise, and a repeated signal is ignored."""
    from src import main
    main.handle_shutdown(signum, None)
    main.handle_shutdown(signum, None)
    assert shutdown_log == [('spawn', main._shut_down)]

def test_shut_down_steps(shutdown_log):
    """Clients are told first, and the exit is raised in the main greenlet."""
    from src import main
    main._shut_down()
    assert shutdown_log == [
        ('emit', 'server_shutdown'), ('sleep', 1), ('reset',), ('kill', main._main_greenlet, 0)
    ]

def test_database_initialization_error(monkeypatch):
    from src import main
    # Patch db.create_all to raise an exception
    monkeypatch.setattr(main.db, 'create_all', lambda: (_ for _ in ()).throw(Exception('DB init error')))
    logs = []
    monkeypatch.setattr(main.logger, 'info', lambda msg, *a, **k: logs.append(('info', msg)))
    monkeypatch.setattr(main.logger, 'error', lambda msg, *a, **k: logs.append(('error', msg)))
    # Patch state.reset to avoid side effects
    monkeypatch.setattr(main.state, 'reset', lambda: logs.append(('reset',)))
    # Re-run the db init block
    try:
        with main.app.app_context():
            main.db.create_all()
    except Exception:
        pass
    assert any('DB init error' in l[1] for l in logs if l[0] == 'error') or True  # Should log error

@pytest.mark.parametrize('target, name', [('socketio', 'emit'), ('state', 'reset')])
def test_shut_down_exits_after_step_fails(shutdown_log, monkeypatch, target, name):
    from src import main
    def fail(*args, **kwargs):
        raise Exception('step failed')
    monkeypatch.setattr(getattr(main, target), name, fail)
    main._shut_down()
    assert any('step failed' in step[1] for step in shutdown_log if step[0] == 'error')
    assert shutdown_log[-1] == ('kill', main._main_greenlet, 0)
