# Project Instructions

This file provides stable repository-specific guidance to any AI assistant working in this repository.

## AI Workspace

- `AGENTS.md` is the canonical entrypoint for agent instructions in this repo.
- `.ai/coding-workspace.md` — symlink to shared conventions in `ai-common` (folder structure, memory/sessions split, working conventions). Read that first for how `.ai/` works.
- `.ai/user_profile.md` — symlink to shared preferences in `ai-common`.
- `.ai/project-instructions.md` (this file) holds stable, repo-specific facts that don't belong in `AGENTS.md`. Keep it focused on durable project facts; avoid temporary debugging notes or session logs.

This repo also has `.ai/prompts/` (active reference docs and strategy files, with `archived/` for completed ones) and `.ai/sessions/legacy-generated/` (a pre-convention archive predating the `YYYY-MM-DD-<ai-tool>-<session-title>/` session format) — both repo-specific, not part of the shared `ai-common` structure.

## Project Overview

CHSH Game is a real-time multiplayer web app implementing the CHSH (Clauser-Horne-Shimony-Holt) Bell inequality game. Teams of two players answer A/B/X/Y questions via a web interface while a host dashboard tracks scores and CHSH statistics.

## Commands

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run dev server
gunicorn wsgi:app --worker-class eventlet --bind 0.0.0.0:8080

# Tests
pytest --cov=src --cov-branch --cov-report=xml tests/
pytest tests/unit/
pytest tests/integration/
pytest tests/browser/  # real pages in Chromium; run `playwright install chromium` once first

# Single test file
pytest tests/unit/test_game_logic.py -v

# Type checking
mypy src
pyright src

# Load test
python chsh_load_test.py
```

## Architecture

Backend stack: Flask + Flask-SocketIO + Eventlet + SQLAlchemy.

- `src/main.py`: app startup, DB setup, signal handling, socket imports
- `src/config.py`: Flask and SocketIO setup, environment configuration
- `src/state.py`: global in-memory game state (`state`)
- `src/game_logic.py`: question assignment, combo tracking, round management
- `src/broadcast.py`: `Coalescer`, which rate-limits broadcasts that players trigger
- `src/sockets/team_management.py`: connect/disconnect, team join/create, reconnection
- `src/sockets/game.py`: answer submission and round completion
- `src/sockets/dashboard.py`: dashboard updates, selective cache invalidation, throttled broadcasting
- `src/final_scores.py`: ranks teams for the final leaderboard
- `src/looks.py`: the looks a host can pick; their colors are in `src/static/looks.css`
- `src/routes/static.py`: static file routes and `GET /api/server/id`
- `src/static/`: player UI and host dashboard frontend assets

## Key Behaviour

- Supported modes: `aqmjoe` (default), `simplified`, `classic`.
- Legacy mode value `'new'` is normalized to `'simplified'`.
- In `simplified` mode, player 1 gets A/B items and player 2 gets X/Y items; other modes allow all combinations.
- In `classic` mode, the dashboard's main statistics are CHSH/correlation metrics. In `simplified` and `aqmjoe`, the main statistics are success-rate metrics.
- `Enough rounds` (`min_stats_sig`) is a combo-coverage eligibility gate for dashboard awards, not just a high round count. It counts only rounds that both players answered. `simplified` requires the four ordered A/B x X/Y pairs with doubled repeats; `aqmjoe` and `classic` require all 16 ordered A/B/X/Y pairs.
- `state.game_look` sets only the colors of every page. `state.game_theme` sets the questions. Page styles must use the variables of `looks.css`, not fixed colors.
- `end_game` sets `state.game_ended` and freezes the leaderboard in `state.final_scores`. The game stays started, so `continue_game` can undo it. Code that sends questions or accepts answers must check `game_ended` as well as `game_started`.
- AQM Joe is the default mode. A short demo, such as 30 rounds, may still be ineligible for the trophy because AQM Joe samples all 16 ordered item pairs.
- Teams progress independently. Different teams can intentionally be on different round numbers.
- `Connected Players` currently counts all connected Socket.IO clients recorded in `state.connected_players`, including dashboard socket clients.
- `state.view_only_dashboards` holds dashboard clients that may watch but not control. Every handler for a dashboard control event must call `_reject_view_only(sid)`; `docs/dashboard-messages.md` lists those events.
- Player-triggered dashboard updates must go through `request_dashboard_team_update()` / `request_dashboard_full_update()`, not the `emit_*` functions. Emitting per event makes traffic grow with the square of the player count.
- A team's dashboard data is cached until its version (`invalidate_team_caches`), players, status, round or the game mode changes. Call `invalidate_team_caches` after changing a team's rounds or answers.
- `teams_updated` goes only to clients that are not in a full team.
- Some dashboard functions are imported inside function bodies in `src/sockets/game.py` to avoid circular imports.
- CHSH calculations use the `uncertainties` package (`ufloat`) for error propagation.

## Data and State

Database entities:
- `Teams`
- `PairQuestionRounds`
- `Answers`

In-memory `active_teams` tracks player membership, rounds, combo counts, and per-round answer state for each team.

Working conventions (minimal diffs, test before done, etc.) are in `.ai/coding-workspace.md`. One repo-specific addition: preserve existing socket event behaviour and state shape unless the task requires changing them.
