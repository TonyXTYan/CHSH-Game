"""The looks (colors and shape) a host can pick for every player page and dashboard.

To add a look, add it here and give it a block of colors in src/static/looks.css.
"""
import logging
import os
from typing import Dict

logger = logging.getLogger(__name__)

# {name used in looks.css: label in the dashboard's menu}
GAME_LOOKS: Dict[str, str] = {
    'clean': 'Clean, light or dark to match each device',
    'clean-light': 'Clean white',
    'clean-dark': 'Clean black',
    'green-table': 'Green card table',
}


def get_default_look() -> str:
    """The look a server starts with. Set GAME_LOOK to change it."""
    look = os.environ.get('GAME_LOOK', '').strip() or 'clean'
    if look not in GAME_LOOKS:
        logger.warning(f"Unknown GAME_LOOK '{look}'. Use one of: {', '.join(GAME_LOOKS)}")
        return 'clean'
    return look
