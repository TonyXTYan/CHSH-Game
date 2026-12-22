"""The player page judges rounds itself, so its rules must match the server's scoring."""
import itertools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from src.sockets.dashboard import _is_aqmjoe_success

THEMES_JS = Path(__file__).parents[2] / 'src' / 'static' / 'themes.js'
ROUNDS = list(itertools.product('ABXY', 'ABXY', (True, False), (True, False)))
SCRIPT = """
global.window = {};
global.document = { getElementById: () => null };
require('vm').runInThisContext(require('fs').readFileSync(process.argv[1], 'utf8'));
const [theme, mode, rounds] = JSON.parse(process.argv[2]);
window.themeManager.setTheme(theme);
window.themeManager.setMode(mode);
console.log(JSON.stringify(rounds.map(r => window.themeManager.judgeRound(...r))));
"""


def should_match_unless_b_and_y(p1_item, p2_item, p1_answer, p2_answer):
    return (p1_answer != p2_answer) == ({p1_item, p2_item} == {'B', 'Y'})


@pytest.mark.skipif(shutil.which('node') is None, reason='needs Node.js')
@pytest.mark.parametrize('theme,mode,is_success', [
    ('aqmjoe', 'aqmjoe', _is_aqmjoe_success),
    ('classic', 'simplified', should_match_unless_b_and_y),
    ('classic', 'classic', should_match_unless_b_and_y),
    ('food', 'simplified', should_match_unless_b_and_y),
    ('food', 'classic', should_match_unless_b_and_y),
])
def test_round_verdicts_match_scoring(theme, mode, is_success):
    output = subprocess.run(
        ['node', '-e', SCRIPT, str(THEMES_JS), json.dumps([theme, mode, ROUNDS])],
        capture_output=True, text=True, check=True, timeout=30,
    ).stdout

    for game_round, verdict in zip(ROUNDS, json.loads(output), strict=True):
        assert verdict['success'] == is_success(*game_round), game_round
        assert verdict['why']
