"""Tests for the rate limiting of broadcasts and the per-team dashboard cache."""
import time
from unittest.mock import patch

import pytest

from src.broadcast import Coalescer
from src.config import app, db
from src.game_logic import start_new_round_for_pair
from src.models.quiz_models import Answers, PairQuestionRounds, Teams
from src.sockets import dashboard, team_management
from src.state import state

INTERVAL = 0.2


def wait_until(condition, timeout=5.0):
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.005)
    return condition()


class TestCoalescer:
    def test_single_request_runs_without_waiting_for_the_interval(self):
        calls = []
        started = time.monotonic()
        Coalescer(lambda: calls.append(time.monotonic()), min_interval=60).request()
        assert wait_until(lambda: calls)
        assert calls[0] - started < 5

    def test_burst_is_merged_and_final_state_is_sent(self):
        value = 0
        sent = []
        coalescer = Coalescer(lambda: sent.append(value), INTERVAL)
        for value in range(1, 101):
            coalescer.request()
            time.sleep(0.001)
        assert wait_until(lambda: sent and sent[-1] == 100)
        assert len(sent) <= 5  # 100 requests within roughly 0.1-0.4 seconds

    def test_calls_are_spaced_by_the_interval(self):
        times = []
        coalescer = Coalescer(lambda: times.append(time.monotonic()), INTERVAL)
        coalescer.request()
        assert wait_until(lambda: len(times) == 1)
        coalescer.request()
        assert wait_until(lambda: len(times) == 2)
        assert times[1] - times[0] >= INTERVAL * 0.95

    def test_request_made_while_running_is_not_lost(self):
        calls = []

        def broadcast():
            calls.append(1)
            if len(calls) == 1:
                coalescer.request()

        coalescer = Coalescer(broadcast, INTERVAL)
        coalescer.request()
        assert wait_until(lambda: len(calls) == 2)

    def test_slow_broadcast_backs_off(self):
        spans = []

        def broadcast():
            started = time.monotonic()
            time.sleep(0.1)
            spans.append((started, time.monotonic()))

        coalescer = Coalescer(broadcast, min_interval=0.01, load_factor=4)
        coalescer.request()
        assert wait_until(lambda: len(spans) == 1)
        coalescer.request()
        assert wait_until(lambda: len(spans) == 2)
        assert spans[1][0] - spans[0][1] >= 0.35

    def test_keeps_working_after_an_error(self):
        calls = []

        def broadcast():
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError('boom')

        coalescer = Coalescer(broadcast, INTERVAL)
        coalescer.request()
        assert wait_until(lambda: len(calls) == 1)
        coalescer.request()
        assert wait_until(lambda: len(calls) == 2)


@pytest.fixture
def two_teams():
    """Two full teams that have each been asked one question."""
    with app.app_context():
        for model in (Answers, PairQuestionRounds, Teams):
            model.query.delete()
        db.session.commit()
        state.reset()
        dashboard.force_clear_all_caches()
        for name in ('alpha', 'beta'):
            team = Teams(team_name=name, player1_session_id=f'{name}1', player2_session_id=f'{name}2')
            db.session.add(team)
            db.session.commit()
            state.active_teams[name] = {
                'players': [f'{name}1', f'{name}2'], 'team_id': team.team_id, 'current_round_number': 0,
                'combo_tracker': {}, 'answered_current_round': {}, 'status': 'active',
            }
            start_new_round_for_pair(name)
        yield
        for model in (Answers, PairQuestionRounds, Teams):
            model.query.delete()
        db.session.commit()
        state.reset()
        dashboard.force_clear_all_caches()


def fresh_teams():
    dashboard._last_refresh_time = 0
    return {team['team_name']: team for team in dashboard.get_all_teams()}


class TestPerTeamCache:
    def test_only_changed_teams_are_recomputed(self, two_teams):
        fresh_teams()
        real = dashboard._process_single_team_optimized
        with patch.object(dashboard, '_process_single_team_optimized', side_effect=real) as process:
            fresh_teams()
            assert process.call_count == 0
            start_new_round_for_pair('alpha')
            teams = fresh_teams()
            assert [call.args[1] for call in process.call_args_list] == ['alpha']
        assert teams['alpha']['current_round_number'] == 2
        assert teams['beta']['current_round_number'] == 1

    @pytest.mark.parametrize('change', [
        lambda: start_new_round_for_pair('alpha'),
        lambda: state.active_teams['alpha'].update(status='waiting_pair'),
        lambda: state.active_teams['alpha']['players'].remove('alpha2'),
        lambda: setattr(state, 'game_mode', 'classic'),
        lambda: state.active_teams.pop('alpha'),
    ])
    def test_cached_result_equals_a_full_recompute(self, two_teams, change):
        fresh_teams()
        change()
        cached = fresh_teams()
        dashboard.force_clear_all_caches()
        assert cached == fresh_teams()

    def test_batched_refresh_leaves_nothing_to_recompute(self, two_teams):
        dashboard._refresh_team_data_in_batches()
        assert all(dashboard._team_data_is_fresh(team) for team in Teams.query.all())

    def test_team_that_changes_during_a_refresh_is_recomputed(self, two_teams):
        real = dashboard._process_single_team_optimized

        def change_beta_after_the_queries(*args):
            if args[1] == 'alpha':
                start_new_round_for_pair('beta')
            return real(*args)

        teams = Teams.query.order_by(Teams.team_id).all()
        with patch.object(dashboard, '_process_single_team_optimized', side_effect=change_beta_after_the_queries):
            dashboard._refresh_team_data(teams)
        cached = fresh_teams()
        dashboard.force_clear_all_caches()
        assert cached == fresh_teams()

    def test_deleted_teams_disappear(self, two_teams):
        fresh_teams()
        beta_id = state.active_teams.pop('beta')['team_id']
        PairQuestionRounds.query.filter_by(team_id=beta_id).delete()
        Teams.query.filter_by(team_id=beta_id).delete()
        db.session.commit()
        assert set(fresh_teams()) == {'alpha'}


class TestTeamsUpdatedRecipients:
    def broadcast(self):
        with patch.object(team_management.socketio, 'emit') as emit:
            team_management._broadcast_teams_updated()
        return emit

    def test_skips_full_teams_and_dashboards(self, two_teams):
        state.active_teams['beta']['players'].remove('beta2')
        state.connected_players.update({'alpha1', 'alpha2', 'beta1', 'beta2', 'newcomer', 'host'})
        state.dashboard_clients.add('host')
        emit = self.broadcast()
        assert sorted(emit.call_args.kwargs['to']) == ['beta1', 'beta2', 'newcomer']

    def test_sends_nothing_when_nobody_needs_it(self, two_teams):
        state.connected_players.update({'alpha1', 'alpha2', 'beta1', 'beta2'})
        assert self.broadcast().call_count == 0


class TestStartGame:
    """Starting many teams yields to other handlers, which can change the game in the meantime."""

    def start_with(self, during_yield):
        teams = {f'team{i}': {'players': ['a', 'b'], 'current_round_number': 0} for i in range(12)}
        state.active_teams.update(teams)
        state.dashboard_clients.add('host')
        started = []
        try:
            with app.test_request_context('/') as ctx, \
                 patch.object(dashboard, 'start_new_round_for_pair', side_effect=started.append), \
                 patch.object(dashboard.socketio, 'emit'), \
                 patch.object(dashboard.socketio, 'sleep', side_effect=lambda _: during_yield()):
                ctx.request.sid = 'host'
                dashboard.on_start_game()
        finally:
            state.reset()
        return started

    def test_starts_every_team_once(self):
        assert self.start_with(lambda: None) == [f'team{i}' for i in range(12)]

    def test_stops_when_the_game_is_reset(self):
        started = self.start_with(lambda: setattr(state, 'game_started', False))
        assert started == [f'team{i}' for i in range(dashboard.TEAM_REFRESH_BATCH)]

    def test_skips_teams_that_changed(self):
        def during_yield():
            state.active_teams['team10'] = {'players': ['c', 'd'], 'current_round_number': 0}
            state.active_teams['team11']['current_round_number'] = 1

        assert self.start_with(during_yield) == [f'team{i}' for i in range(10)]
