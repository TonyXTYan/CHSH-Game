"""Runs dashboard.js in Node with a stand-in page, to catch errors that stop its handlers partway."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC_DIR = Path(__file__).resolve().parents[2] / "src" / "static"

# Every element exists and accepts any property. Handlers registered by the page are kept so they can be fired.
HARNESS = """
const fs = require('fs');
const [source, pathname, calls] = [fs.readFileSync(process.argv[1], 'utf8'), process.argv[2], process.argv[3]];
const elements = {}, handlers = {}, storage = {};
function element(id) {
    return elements[id] ??= {
        id, style: {}, textContent: '', innerHTML: '', className: '', value: '', checked: false,
        classList: { add() {}, remove() {}, contains: () => false },
        addEventListener(name, handler) { handlers[`${id}:${name}`] = handler; },
        removeEventListener() {}, querySelector: () => element(`${id} child`), querySelectorAll: () => [],
    };
}
const listen = (target) => (name, handler) => { handlers[`${target}:${name}`] = handler; };
const document = {
    body: element('body'), visibilityState: 'visible', addEventListener: listen('document'),
    getElementById: element, querySelector: element, querySelectorAll: () => [],
};
const window = { location: { pathname, origin: 'http://localhost' }, addEventListener: listen('window') };
const localStorage = {
    getItem: (key) => storage[key] ?? null, setItem(key, value) { storage[key] = value; }, removeItem(key) { delete storage[key]; },
};
const io = () => ({ connected: false, on: listen('socket'), emit() {} });
const quiet = { log() {}, error() {} };
new Function('document', 'window', 'localStorage', 'io', 'console', 'setInterval', 'setTimeout', source)(
    document, window, localStorage, io, quiet, () => 0, () => 0);
for (const name of JSON.parse(calls)) {
    handlers[name]({});
}
process.stdout.write(JSON.stringify(elements));
"""


def run_page(pathname, *events):
    """Load the page script, fire the events in order, and return the resulting elements."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    result = subprocess.run(
        [node, "-e", HARNESS, str(STATIC_DIR / "dashboard.js"), pathname, json.dumps(events)],
        capture_output=True, encoding="utf-8", timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize("pathname", ["/dashboard", "/dashboard/view"])
def test_page_setup_finishes_before_any_server_data(pathname):
    elements = run_page(pathname, "window:load", "show-inactive:change", "sort-teams:change")

    # These come from the last steps of the page setup
    assert elements["header-stat1"]["textContent"] == "Success Rate % 🏆"
    assert elements["header-stat4"]["style"]["display"] == "none"
    assert elements["theme-dropdown"]["value"] == "aqmjoe"


@pytest.mark.parametrize("pathname", ["/dashboard", "/dashboard/view"])
def test_server_shutdown_clears_counts_and_controls(pathname):
    elements = run_page(pathname, "window:load", "socket:game_started", "socket:server_shutdown")

    assert elements["connected-players-count"]["textContent"] == "0"
    assert elements["ready-players-count"]["textContent"] == "0"
    assert elements["start-game-btn"]["textContent"] == "Start Game"
    assert elements["pause-game-btn"]["style"]["display"] == "none"
    assert elements["reset-game-btn"]["style"]["display"] == "none"
