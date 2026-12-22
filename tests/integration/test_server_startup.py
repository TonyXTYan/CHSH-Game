"""A restarted server keeps team names but starts a fresh game."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from src.models.quiz_models import db

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[2]


def test_startup_clears_the_old_game(tmp_path):
    url = f"sqlite:///{tmp_path / 'game.db'}"
    engine = create_engine(url)
    db.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO teams (team_id, team_name, is_active) VALUES (1, 'Playing', 1), (2, 'Gone', 0)"))
        connection.execute(text(
            "INSERT INTO pair_question_rounds (round_id, team_id, round_number_for_team, player1_item, player2_item)"
            " VALUES (1, 1, 1, 'A', 'X')"))
        connection.execute(text(
            "INSERT INTO answers (team_id, player_session_id, question_round_id, assigned_item, response_value)"
            " VALUES (1, 'old', 1, 'A', 1)"))

    subprocess.run([sys.executable, '-c', 'import src.main'], cwd=ROOT, check=True, timeout=60,
                   env={**os.environ, 'DATABASE_URL': url})

    with engine.connect() as connection:
        assert connection.execute(text('SELECT team_name, is_active FROM teams')).all() == [('Playing', 0)]
        assert connection.execute(text('SELECT count(*) FROM answers')).scalar() == 0
        assert connection.execute(text('SELECT count(*) FROM pair_question_rounds')).scalar() == 0
    engine.dispose()
