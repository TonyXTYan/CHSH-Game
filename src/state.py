import logging
from typing import Any, Dict, List, NotRequired, Optional, Set, Tuple, TypedDict

from src.looks import get_default_look

logger = logging.getLogger(__name__)


class TeamState(TypedDict):
    players: List[str]  # Session IDs
    team_id: int
    current_round_number: int
    combo_tracker: Dict[Tuple[str, str], int]
    answered_current_round: Dict[str, bool]  # {sid: True}
    status: str
    player_slots: NotRequired[Dict[str, int]]  # {sid: slot number}
    current_db_round_id: NotRequired[Optional[int]]  # Absent until the team's first question
    needs_round: NotRequired[bool]


class DisconnectedPlayer(TypedDict):
    player_session_id: str
    player_slot: int
    disconnect_time: float


class AppState:
    def __init__(self):
        self.active_teams: Dict[str, TeamState] = {}  # {team_name: team state}
        self.player_to_team: Dict[str, str] = {}  # {sid: team_name}
        self.connected_players: Set[str] = set()  # All connected player SIDs
        self.dashboard_clients: Set[str] = set() # Stores SIDs of connected dashboard clients
        self.view_only_dashboards: Set[str] = set()  # The dashboard_clients that get updates but may not control the game
        self.game_started = False # Track if game has started
        self.game_paused = False # Track if game is paused
        self.game_ended = False  # The host ended the game to show the scores. It stays started, so that the host can carry on.
        self.final_scores: Optional[Dict[str, Any]] = None  # The final leaderboard while the game is ended, from build_final_scores
        self.answer_stream_enabled = False # Track if answer streaming is enabled
        # Internal storage for game mode with normalization
        self._game_mode = 'aqmjoe'  # Track current game mode: 'classic', 'simplified', or 'aqmjoe'
        self.game_theme = 'aqmjoe'  # Track current game theme: 'classic', 'food', etc.
        self.highlight_quantum = False  # Whether dashboards highlight teams with has_quantum_sign (AQM Joe only)
        self.game_look = get_default_look()  # Colors of every page, a key of GAME_LOOKS. Separate from game_theme, which sets the questions.
        # Store team ID to team name mapping for faster lookups
        self.team_id_to_name: Dict[int, str] = {} # {team_id: team_name}
        # Track disconnected players for reconnection - maps team_name to disconnected player info
        self.disconnected_players: Dict[str, DisconnectedPlayer] = {}  # {team_name: who left}

    @property
    def game_mode(self):
        return self._game_mode

    @game_mode.setter
    def game_mode(self, value):
        if value == 'new':
            # Deprecated alias handling
            logger.warning('Deprecated mode "new" encountered; falling back to "simplified"')
            self._game_mode = 'simplified'
            return
        if value in ('classic', 'simplified', 'aqmjoe'):
            self._game_mode = value
        else:
            logger.error(f"Unsupported game mode '{value}' provided; keeping previous mode '{self._game_mode}'")

    def reset(self):
        self.active_teams.clear()
        self.player_to_team.clear()
        self.connected_players.clear()
        self.dashboard_clients.clear()
        self.view_only_dashboards.clear()
        self.team_id_to_name.clear()
        self.disconnected_players.clear()
        self.game_started = False
        self.game_paused = False
        self.game_ended = False
        self.final_scores = None
        self.answer_stream_enabled = False
        self.game_mode = 'aqmjoe'  # Reset game mode to aqmjoe
        self.game_theme = 'aqmjoe'  # Reset game theme to aqmjoe
        self.highlight_quantum = False
        self.game_look = get_default_look()

    def get_player_slot(self, team_name, sid):
        """Get the database player slot (1 or 2) for a session ID in a team"""
        team_info = self.active_teams.get(team_name)
        if not team_info:
            return None
        return team_info.get('player_slots', {}).get(sid)
    
    def set_player_slot(self, team_name, sid, slot):
        """Set the database player slot for a session ID in a team"""
        team_info = self.active_teams.get(team_name)
        if team_info:
            if 'player_slots' not in team_info:
                team_info['player_slots'] = {}
            team_info['player_slots'][sid] = slot

# Backwards‑compatibility alias for tests
class GameState(AppState):
    pass

# Create singleton instance for state
state = AppState()
