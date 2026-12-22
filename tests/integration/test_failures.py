"""A fault in one place must not stop the game for everyone."""
import pytest

import src.sockets.dashboard as dashboard

pytestmark = pytest.mark.integration


def test_a_team_that_cannot_be_scored_does_not_hide_the_others(connect, host, pair, monkeypatch):
    connect('create_team', {'team_name': 'Broken'})
    host.emit('start_game')
    original = dashboard._compute_success_metrics_optimized

    def fail_for_broken(team_id, *args, **kwargs):
        if team_id == dashboard.state.active_teams['Broken']['team_id']:
            raise ValueError('bad data')
        return original(team_id, *args, **kwargs)

    monkeypatch.setattr(dashboard, '_compute_success_metrics_optimized', fail_for_broken)
    dashboard.force_clear_all_caches()

    assert [team['team_name'] for team in dashboard.get_all_teams()] == ['Pair']
