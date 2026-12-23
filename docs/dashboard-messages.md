# Dashboard messages

Socket.IO messages the host dashboard uses, for anyone building another view of the game.
This describes current behaviour. There is no versioned public API yet, so update this file when a listed name or field changes.

## Getting updates

1. Connect and emit `dashboard_join` with `{"view_only": true}`. The server replies with `dashboard_update`.
2. For the `teams` list, emit `set_teams_streaming` with `{"enabled": true}`, then `request_teams_update`. Otherwise `teams` is empty.

## View-only and host dashboards

- With `{"view_only": true}`, a client gets every update below but cannot control the game. The page at `/dashboard/view` does this.
- Without it, `dashboard_join` makes the client a host dashboard, as `/dashboard` does.
- The server answers these control events from a view-only client with `error` (`message`) and changes nothing: `start_game`, `pause_game`, `restart_game`, `toggle_game_mode`, `change_game_theme`, `set_theme_and_mode`, `change_game_look`, `set_quantum_highlight`, `end_game`, `continue_game`.
- View-only lasts until the client disconnects. Emitting `dashboard_join` again without the flag does not lift it. Send the flag again after a reconnect, because that is a new connection.

**There is no host login.** View-only limits a connection, not a person: anyone who opens `/dashboard`, or connects again without the flag, can control the game.

## Messages to the dashboard

| Event | Sent | Fields |
|---|---|---|
| `dashboard_update` | On join, on request, and when clients connect or the game state changes | The counts below, `total_answers_count`, `teams`, `game_state` |
| `team_status_changed_for_dashboard` | When teams or rounds change | The counts below, `teams` |
| `new_answer_for_dashboard` | On every answer | `timestamp`, `team_name`, `team_id`, `player_session_id`, `question_round_id`, `assigned_item`, `response_value` |
| `game_state_changed` | On start and reset | `game_started` |
| `connection_established` | On connecting | `game_look`, `highlight_quantum`, `game_mode`, `game_theme`, `game_started`, `available_teams`, `final_scores` |
| `game_look_changed` | When a host picks a look | `look` |
| `quantum_highlight_changed` | To dashboards, when a host turns the quantum highlight on or off | `enabled` |
| `final_scores_changed` | When a host ends the game, carries on, or resets an ended game | `final_scores` |

- Counts: `connected_players_count` (every connected client, dashboards included), `active_teams_count`, `ready_players_count`.
- `game_state`: `started`, `streaming_enabled`, `mode`, `theme`, and `paused`. `streaming_enabled` is always false and the page ignores it: each dashboard keeps its own answer log setting. A pause or resume is announced to dashboards by `dashboard_update`.
- A look sets only the colors, for players and dashboards alike. `GET /api/looks` lists the `name` and `label` of each. A host picks one by emitting `change_game_look` with `{"look": name}`.
- The quantum highlight marks teams whose `quantum_sign` is true. A host sets it by emitting `set_quantum_highlight` with `{"enabled": true}` or `false`. It starts off, and a reset of the game keeps it.
- Player-triggered updates of the first two events are merged to at most one of each per second. The last change is always sent. Do not count messages to count events.

## The end of the game

- `end_game` stops the game and shows everyone the final scores. The server then refuses answers, and `start_game`. No answers are lost: `continue_game` undoes it, and `restart_game` clears the scores for a new game.
- `game_state.started` stays true while the game is ended. The game is ended while `final_scores` is not null.
- `final_scores` is fixed when the game ends. It goes to players and dashboards alike:
  - `mode`: the game mode the scores are for.
  - `enough_rounds`: false if no team had enough rounds for an award. Then every team with at least half the rounds of the busiest team is ranked.
  - `teams`: ranked teams first, best first, then the unranked ones. Teams that finished no round are left out.
- Fields of each of these teams: `team_name`, `place` (null if it played too few rounds; tied teams share a place), `scored` and `total` rounds, `chsh` (ranks the teams in classic mode; other modes use the share of rounds scored), `green_green_rounds`, `quantum_sign`, and `kinds`, a list of `kind`, `scored` and `total`.
- Kinds are `color_food`, `food_food` and `color_color` in AQM Joe mode, and `different` (B with Y) and `same` in the others.

## Fields of a team

- Identity and progress: `team_id`, `team_name`, `is_active`, `status`, `created_at`, `current_round_number`, `min_stats_sig` (enough rounds for an award).
- `classic_stats` holds the correlation metrics and `new_stats` the success-rate metrics. Both use the same field names, so the meaning depends on which one you read:
  - CHSH value: `classic_stats.cross_term_combination_statistic`
  - Success rate: `new_stats.trace_average_statistic`
  - Each value has a matching `..._uncertainty`, which can be null.
- `green_green_rounds`: rounds that asked both players for a color and got Green from both. Only meaningful in AQM Joe mode.
- `quantum_sign`: true for an AQM Joe team with at least one such round, enough rounds for an award, and no misses. Without quantum help, a team gets n such rounds before its first miss at most 1 time in 2^n, so one or two are a hint and not proof. Always false in other modes.
- `correlation_stats`, `correlation_matrix` and `correlation_labels` follow the current game mode.
- Internal, do not rely on: `history_hash1`, `history_hash2`, `player1_sid`, `player2_sid`.
